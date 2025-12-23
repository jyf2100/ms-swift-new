# 训练服务
"""
MS-SWIFT 训练服务实现
基于现有 Swift 训练器的异步训练服务
"""

import asyncio
import json
import logging
import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set, Any

import redis
from fastapi import HTTPException

from ..models.requests import TrainingJobRequest, TrainingControlRequest
from ..models.responses import (
    TrainingJobResponse, TrainingJobDetails, TrainingProgress,
    ResourceAllocation, TrainingControlResponse, TrainingStatisticsResponse
)
from ..models.requests import ModelConfiguration, HardwareRequirements, ValidationRule
from ..utils.config import Settings, get_settings, SwiftConfig, TrainingConfigValidator
from ..utils.logging import get_logger, log_performance, log_error, PerformanceLogger

logger = get_logger(__name__)


class TrainingJob:
    """训练任务实体"""

    def __init__(
        self,
        job_id: str,
        request: TrainingJobRequest,
        settings: Settings
    ):
        self.job_id = job_id
        self.request = request
        self.settings = settings
        self.status = "PENDING"
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None

        # 进度信息
        self.progress = TrainingProgress(
            currentEpoch=0,
            currentStep=0,
            totalSteps=0,
            timestamp=datetime.utcnow()
        )

        # 资源分配
        self.resource_allocation = ResourceAllocation(
            cpuCores=4,
            memoryGB=8.0,
            diskSpaceGB=50.0,
            utilizationPercentage=0.0
        )

        # 错误信息
        self.error_message: Optional[str] = None
        self.logs: List[str] = []

        # 控制标志
        self.should_pause = False
        self.should_stop = False
        self.force_stop = False

        # Swift 特定
        self.trainer = None
        self.training_args = None
        self.output_dir = Path(settings.DEFAULT_MODEL_CACHE_DIR) / "trainings" / job_id

        # 回调和事件
        self.event_callbacks = []
        self.progress_callbacks = []

    def add_event_callback(self, callback):
        """添加事件回调"""
        self.event_callbacks.append(callback)

    def add_progress_callback(self, callback):
        """添加进度回调"""
        self.progress_callbacks.append(callback)

    def _notify_event(self, event_type: str, data: dict):
        """通知事件"""
        for callback in self.event_callbacks:
            try:
                callback(self.job_id, event_type, data)
            except Exception as e:
                logger.error(f"事件回调失败: {e}")

    def _notify_progress(self, progress: TrainingProgress):
        """通知进度更新"""
        self.progress = progress
        self.updated_at = datetime.utcnow()

        for callback in self.progress_callbacks:
            try:
                callback(self.job_id, progress)
            except Exception as e:
                logger.error(f"进度回调失败: {e}")

    def add_log(self, message: str):
        """添加日志"""
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        self.logs.append(log_entry)
        logger.info(f"[训练任务 {self.job_id}] {message}")

    def update_status(self, new_status: str, error_message: str = None):
        """更新状态"""
        old_status = self.status
        self.status = new_status
        self.updated_at = datetime.utcnow()

        if error_message:
            self.error_message = error_message

        # 状态变更事件
        self._notify_event("STATUS_CHANGE", {
            "old_status": old_status,
            "new_status": new_status,
            "timestamp": self.updated_at.isoformat(),
            "error_message": error_message
        })

    def to_response(self) -> TrainingJobDetails:
        """转换为响应对象"""
        return TrainingJobDetails(
            success=True,
            message="获取训练任务详情成功",
            jobId=self.job_id,
            jobName=self.request.jobName,
            status=self.status,
            progress=self.progress,
            modelConfiguration=self._build_model_configuration(),
            resourceAllocation=self.resource_allocation,
            createdAt=self.created_at,
            updatedAt=self.updated_at,
            startedAt=self.started_at,
            completedAt=self.completed_at,
            errorMessage=self.error_message,
            logs=self.logs[-100:]  # 只返回最近100条日志
        )

    def _build_model_configuration(self) -> ModelConfiguration:
        model_info = None
        for m in SwiftConfig.get_supported_models():
            if m.get("path") == self.request.modelId:
                model_info = m
                break
        model_id = self.request.modelId
        model_name = model_info.get("name") if model_info else self.request.modelId
        model_type = model_info.get("type") if model_info else "causal_lm"
        template = model_info.get("template") if model_info else "qwen"
        template_config = {}
        supported_tuners = model_info.get("tuning_methods", []) if model_info else ["lora", "qlora", "full"]
        quant_opts = model_info.get("quantization", []) if model_info else ["bnb4", "gptq4", "awq4"]
        mem_gb = float(model_info.get("memory_gb", 8)) if model_info else 8.0
        hw = HardwareRequirements(
            minMemoryGB=mem_gb,
            recommendedGPUs=[],
            minVRAMGB=mem_gb
        )
        rules: list[ValidationRule] = []
        return ModelConfiguration(
            modelId=model_id,
            modelName=model_name,
            modelType=model_type,
            template=template,
            templateConfig=template_config,
            supportedTuners=supported_tuners,
            quantizationOptions=quant_opts,
            hardwareRequirements=hw,
            validationRules=rules
        )


class SwiftTrainingAdapter:
    """Swift训练器适配器"""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = get_logger("swift_adapter")

        # 确保Swift项目路径
        self.swift_root = Path(settings.SWIFT_PROJECT_ROOT)
        if not self.swift_root.exists():
            raise ValueError(f"Swift项目路径不存在: {self.swift_root}")

    def create_training_args(self, job: TrainingJob) -> dict:
        """创建训练参数"""
        request = job.request

        # 基础参数
        args = {
            "model_name_or_path": request.modelId,
            "dataset": request.datasetId,
            "train_type": request.trainingParameters.tunerType,
            "output_dir": str(job.output_dir),
            "overwrite_output_dir": True,

            # 训练参数
            "learning_rate": request.trainingParameters.learningRate,
            "per_device_train_batch_size": request.trainingParameters.batchSize,
            "num_train_epochs": request.trainingParameters.epochs,
            "gradient_accumulation_steps": request.trainingParameters.gradientAccumulationSteps,
            "lr_scheduler_type": request.trainingParameters.lrSchedulerType,
            "warmup_ratio": request.trainingParameters.warmupRatio,

            # 优化器配置
            "optim": request.trainingParameters.optimizerType,
            "weight_decay": request.trainingParameters.weightDecay,
            "max_grad_norm": request.trainingParameters.maxGradNorm,

            # 序列配置
            "max_length": request.trainingParameters.maxSequenceLength,

            # LoRA配置
            "lora_rank": request.trainingParameters.loraR,
            "lora_alpha": request.trainingParameters.loraAlpha,
            "lora_dropout": request.trainingParameters.loraDropout,

            # 评估配置
            "evaluation_strategy": "steps",
            "eval_steps": 500,
            "save_steps": 500,
            "save_total_limit": 3,
            "load_best_model_at_end": True,
            "metric_for_best_model": "eval_loss",
            "greater_is_better": False,

            # 日志配置
            "logging_steps": 10,
            "logging_dir": str(job.output_dir / "logs"),

            # 检查点配置
            "save_strategy": "steps",
            "checkpointing": True,

            # 混合精度和梯度检查点
            "fp16": True,
            "gradient_checkpointing": True,
            "dataloader_num_workers": 2,

            # 分布式配置
            "ddp_find_unused_parameters": False,
            "remove_unused_columns": False,
        }

        # 量化配置
        if request.trainingParameters.quantizationBits:
            args.update({
                "quantization_bit": request.trainingParameters.quantizationBits,
                "quantization_type": request.trainingParameters.quantizationType,
                "load_in_4bit": request.trainingParameters.quantizationBits == 4,
                "load_in_8bit": request.trainingParameters.quantizationBits == 8,
            })

        # 分布式配置
        if request.trainingParameters.distributed and request.trainingParameters.numGpus > 1:
            args.update({
                "multi_gpu": True,
                "ddp_backend": "nccl",
                "local_rank": int(os.getenv("LOCAL_RANK", 0)),
            })

        return args

    def create_trainer(self, job: TrainingJob):
        """创建Swift训练器"""
        try:
            # 设置环境变量
            os.environ["CUDA_VISIBLE_DEVICES"] = ",".join(
                job.resource_allocation.gpuIds
            ) if job.resource_allocation.gpuIds else "0"

            # 切换到Swift项目目录
            original_cwd = os.getcwd()
            os.chdir(self.swift_root)

            # 导入Swift模块
            import sys
            sys.path.insert(0, str(self.swift_root))

            from swift.llm import (
                ModelArguments, DatasetArguments, SftArguments,
                prepare_model_template, get_dataset, get_template
            )

            # 创建训练参数
            args = self.create_training_args(job)
            job.training_args = args

            # 创建Swift参数对象
            model_args = ModelArguments(
                model_name_or_path=args["model_name_or_path"]
            )

            dataset_args = DatasetArguments(
                dataset=args["dataset"]
            )

            sft_args = SftArguments(
                **{k: v for k, v in args.items()
                   if k in SftArguments.__dataclass_fields__}
            )

            # 准备模型和模板
            model, template = prepare_model_template(
                model_args.model_name_or_path,
                model_type=model_args.model_type,
                tune_type=sft_args.tune_type,
                template_type=sft_args.template_type,
                load_model=False  # 延迟加载
            )

            # 获取数据集
            train_dataset, val_dataset = get_dataset(
                sft_args.dataset,
                template=template,
                model=model,
                split='train',
                random_state=sft_args.seed
            )

            # 创建训练器
            from swift.tuners import prepare_model
            from swift.trainers import TrainerFactory

            # 准备模型进行微调
            model = prepare_model(
                model,
                model_type=sft_args.model_type,
                tune_type=sft_args.tune_type,
                tuner_backend=sft_args.tuner_backend,
                lora_rank=sft_args.lora_rank,
                lora_alpha=sft_args.lora_alpha,
                lora_dropout=sft_args.lora_dropout,
                lora_target_modules=sft_args.lora_target_modules,
                lora_bias=sft_args.lora_bias
            )

            # 创建训练器
            trainer_cls = TrainerFactory.get_trainer_cls(model)
            trainer = trainer_cls(
                model=model,
                args=sft_args,
                train_dataset=train_dataset,
                eval_dataset=val_dataset,
                template=template,
                data_collator=None,
                callbacks=[]
            )

            job.trainer = trainer

            # 添加进度回调
            self._setup_progress_callbacks(job, trainer)

            os.chdir(original_cwd)
            self.logger.info(f"Swift训练器创建成功: {job.job_id}")

        except Exception as e:
            os.chdir(original_cwd)
            log_error(e, {"job_id": job.job_id, "action": "create_trainer"}, self.logger)
            raise

    def _setup_progress_callbacks(self, job: TrainingJob, trainer):
        """设置进度回调"""
        class SwiftProgressCallback:
            def __init__(self, job_obj):
                self.job = job_obj

            def on_log(self, args, state, control, logs=None, **kwargs):
                """训练日志回调"""
                if logs:
                    # 更新进度
                    progress = TrainingProgress(
                        currentEpoch=state.epoch,
                        currentStep=state.global_step,
                        totalSteps=state.max_steps,
                        trainingLoss=logs.get('train_loss'),
                        validationLoss=logs.get('eval_loss'),
                        learningRate=state.learning_rate,
                        timestamp=datetime.utcnow()
                    )

                    # 添加其他指标
                    for key, value in logs.items():
                        if key.endswith('_loss') or key.endswith('_accuracy'):
                            progress.metrics[key] = value

                    self.job._notify_progress(progress)

                    # 添加日志
                    log_message = f"Epoch {state.epoch:.2f}, Step {state.global_step}"
                    if 'train_loss' in logs:
                        log_message += f", Loss: {logs['train_loss']:.4f}"

                    self.job.add_log(log_message)

        trainer.add_callback(SwiftProgressCallback(job))

    async def run_training(self, job: TrainingJob):
        """运行训练任务"""
        try:
            job.update_status("RUNNING")
            job.started_at = datetime.utcnow()
            job.started_at.isoformat()

            # 检查暂停标志
            if job.should_pause:
                job.update_status("PAUSED")
                return

            # 检查停止标志
            if job.should_stop or job.force_stop:
                job.update_status("STOPPED", "用户手动停止")
                return

            # 异步执行训练
            loop = asyncio.get_event_loop()
            with ThreadPoolExecutor(max_workers=1) as executor:
                await loop.run_in_executor(
                    executor,
                    self._execute_training,
                    job
                )

        except Exception as e:
            job.update_status("FAILED", str(e))
            log_error(e, {"job_id": job.job_id, "action": "run_training"}, self.logger)

    def _execute_training(self, job: TrainingJob):
        """执行训练（在线程池中运行）"""
        try:
            # 检查控制标志
            if hasattr(job.trainer, 'should_training_stop'):
                job.trainer.should_training_stop = False

            # 开始训练
            job.trainer.train()

            # 训练完成
            if not (job.should_stop or job.force_stop):
                job.update_status("COMPLETED")
                job.completed_at = datetime.utcnow()

        except Exception as e:
            job.update_status("FAILED", str(e))
            raise


class TrainingService:
    """训练服务"""

    def __init__(self):
        self.settings = get_settings()
        self.logger = get_logger(__name__)

        # 活跃训练任务
        self.active_trainings: Dict[str, TrainingJob] = {}

        # 队列中的任务
        self.training_queue: asyncio.Queue = asyncio.Queue()

        # 并发控制
        self.max_concurrent = self.settings.MAX_CONCURRENT_TRAININGS
        self.semaphore = asyncio.Semaphore(self.max_concurrent)

        # Redis 连接
        self.redis_client = redis.from_url(self.settings.REDIS_URL)

        # Swift适配器
        self.swift_adapter = SwiftTrainingAdapter(self.settings)

        # 状态
        self.is_running = True

    def is_healthy(self) -> bool:
        """检查服务健康状态"""
        try:
            # 检查Redis连接
            self.redis_client.ping()

            # 检查Swift路径
            Path(self.settings.SWIFT_PROJECT_ROOT).exists()

            return self.is_running
        except Exception:
            return False

    async def create_training_job(self, request: TrainingJobRequest) -> TrainingJobResponse:
        """创建训练任务"""
        # 验证配置
        is_valid, errors = TrainingConfigValidator.validate_config(
            request.model_dump()
        )

        if not is_valid:
            raise HTTPException(
                status_code=400,
                detail=f"配置验证失败: {'; '.join(errors)}"
            )

        # 生成任务ID
        job_id = str(uuid.uuid4())

        # 创建训练任务
        job = TrainingJob(job_id, request, self.settings)

        # 分配资源
        await self._allocate_resources(job)

        # 保存到活跃任务
        self.active_trainings[job_id] = job

        # 添加到队列
        await self.training_queue.put(job)

        # 创建输出目录
        job.output_dir.mkdir(parents=True, exist_ok=True)

        self.logger.info(f"创建训练任务: {job_id}")

        return TrainingJobResponse(
            success=True,
            message="训练任务创建成功",
            jobId=job_id,
            status=job.status,
            createdAt=job.created_at
        )

    async def get_training_job(self, job_id: str) -> TrainingJobDetails:
        """获取训练任务详情"""
        if job_id not in self.active_trainings:
            raise HTTPException(status_code=404, detail="训练任务不存在")

        job = self.active_trainings[job_id]
        return job.to_response()

    async def get_training_jobs(
        self,
        status: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> tuple[List[TrainingJobDetails], int]:
        """获取训练任务列表"""
        jobs = []

        for job in self.active_trainings.values():
            if status is None or job.status == status:
                jobs.append(job.to_response())

        # 排序（按创建时间倒序）
        jobs.sort(key=lambda x: x.createdAt, reverse=True)

        # 分页
        total = len(jobs)
        start = (page - 1) * page_size
        end = start + page_size
        page_jobs = jobs[start:end]

        return page_jobs, total

    async def control_training_job(
        self,
        job_id: str,
        request: TrainingControlRequest
    ) -> TrainingControlResponse:
        """控制训练任务"""
        if job_id not in self.active_trainings:
            raise HTTPException(status_code=404, detail="训练任务不存在")

        job = self.active_trainings[job_id]
        old_status = job.status

        if request.action == "pause":
            job.should_pause = True
            job.update_status("PAUSED")

        elif request.action == "resume":
            job.should_pause = False
            if job.status == "PAUSED":
                job.update_status("RUNNING")
                await self.training_queue.put(job)

        elif request.action == "stop":
            job.should_stop = True
            job.force_stop = request.force
            if job.status not in ["COMPLETED", "FAILED"]:
                job.update_status("STOPPED", request.reason)

        return TrainingControlResponse(
            success=True,
            message=f"训练任务{request.action}成功",
            jobId=job_id,
            previousStatus=old_status,
            newStatus=job.status,
            action=request.action,
            timestamp=datetime.utcnow()
        )

    async def _allocate_resources(self, job: TrainingJob):
        """分配训练资源"""
        # 这里应该有更复杂的资源分配逻辑
        # 简化实现，假设总是有足够的资源

        if job.request.trainingParameters.distributed:
            gpu_count = job.request.trainingParameters.numGpus
            job.resource_allocation.gpuIds = [str(i) for i in range(gpu_count)]
        else:
            job.resource_allocation.gpuIds = ["0"]

        # 估算资源需求
        job.resource_allocation.memoryGB = 16.0 * len(job.resource_allocation.gpuIds)
        job.resource_allocation.cpuCores = 4 * len(job.resource_allocation.gpuIds)
        job.resource_allocation.utilizationPercentage = 0.0

    async def background_monitor(self):
        """后台监控任务"""
        self.logger.info("启动后台监控任务")

        while self.is_running:
            try:
                # 处理训练队列
                await self._process_training_queue()

                # 更新资源使用情况
                await self._update_resource_usage()

                # 清理完成的任务
                await self._cleanup_completed_jobs()

                # 休眠
                await asyncio.sleep(5)

            except Exception as e:
                self.logger.error(f"后台监控任务出错: {e}")
                await asyncio.sleep(10)

    async def _process_training_queue(self):
        """处理训练队列"""
        while not self.training_queue.empty():
            async with self.semaphore:
                if self.training_queue.empty():
                    break

                job = await self.training_queue.get()

                # 检查任务状态
                if job.status in ["COMPLETED", "FAILED", "STOPPED"]:
                    continue

                if job.status == "PENDING":
                    # 创建Swift训练器
                    self.swift_adapter.create_trainer(job)

                    # 启动训练
                    asyncio.create_task(
                        self.swift_adapter.run_training(job)
                    )

    async def _update_resource_usage(self):
        """更新资源使用情况"""
        # 这里应该实现实际的资源监控
        # 简化实现
        for job in self.active_trainings.values():
            if job.status == "RUNNING":
                # 模拟资源使用
                job.resource_allocation.utilizationPercentage = 85.0

    async def _cleanup_completed_jobs(self):
        """清理完成的任务"""
        current_time = datetime.utcnow()

        for job_id, job in list(self.active_trainings.items()):
            if job.status in ["COMPLETED", "FAILED", "STOPPED"]:
                # 保留24小时
                if (current_time - job.updated_at).total_seconds() > 86400:
                    del self.active_trainings[job_id]
                    self.logger.info(f"清理完成的训练任务: {job_id}")

    async def get_statistics(self) -> TrainingStatisticsResponse:
        """获取训练统计"""
        jobs = list(self.active_trainings.values())

        total_jobs = len(jobs)
        completed_jobs = len([j for j in jobs if j.status == "COMPLETED"])
        failed_jobs = len([j for j in jobs if j.status == "FAILED"])
        running_jobs = len([j for j in jobs if j.status == "RUNNING"])

        success_rate = completed_jobs / total_jobs if total_jobs > 0 else 0.0

        # 计算平均训练时间
        completed_with_duration = [
            j for j in jobs
            if j.status == "COMPLETED" and j.completed_at and j.started_at
        ]

        if completed_with_duration:
            avg_duration = sum(
                (j.completed_at - j.started_at).total_seconds()
                for j in completed_with_duration
            ) / len(completed_with_duration) / 3600  # 转换为小时
        else:
            avg_duration = None

        total_hours = sum(
            (j.updated_at - j.started_at).total_seconds() / 3600
            for j in jobs if j.started_at
        )

        return TrainingStatisticsResponse(
            success=True,
            message="获取训练统计成功",
            totalJobs=total_jobs,
            completedJobs=completed_jobs,
            failedJobs=failed_jobs,
            runningJobs=running_jobs,
            averageTrainingTime=avg_duration,
            successRate=success_rate,
            totalTrainingHours=total_hours
        )

    async def shutdown(self):
        """关闭服务"""
        self.logger.info("正在关闭训练服务...")
        self.is_running = False

        # 停止所有活跃的训练
        for job in self.active_trainings.values():
            if job.status == "RUNNING":
                job.should_stop = True
                job.force_stop = True
                job.update_status("STOPPED", "服务关闭")

        # 等待所有训练完成
        await asyncio.sleep(5)

        self.logger.info("训练服务已关闭")
