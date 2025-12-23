from __future__ import annotations
# API请求模型
"""
MS-SWIFT 训练平台 API 请求模型
基于 Pydantic 的请求验证和序列化
"""

from datetime import datetime
from typing import Dict, List, Optional, Union
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class BaseRequest(BaseModel):
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    request_id: Optional[str] = None


class TrainingJobRequest(BaseRequest):
    """训练任务创建请求"""
    modelId: str = Field(..., description="模型标识符")
    datasetId: str = Field(..., description="数据集标识符")
    trainingParameters: 'TrainingParameters' = Field(..., description="训练参数")
    jobName: Optional[str] = Field(None, description="任务名称")
    description: Optional[str] = Field(None, description="任务描述")
    tags: List[str] = Field(default_factory=list, description="任务标签")

    @field_validator('jobName')
    def validate_job_name(cls, v):
        if v and len(v.strip()) == 0:
            raise ValueError("任务名称不能为空")
        return v.strip() if v else None


class TrainingParameters(BaseModel):
    """训练参数配置"""
    # 基础参数
    learningRate: float = Field(5e-5, ge=1e-6, le=1.0, description="学习率")
    batchSize: int = Field(2, ge=1, le=256, description="批大小")
    epochs: int = Field(3, ge=1, le=1000, description="训练轮数")

    # 优化器配置
    optimizerType: str = Field("adamw", pattern="^(adamw|adam|sgd)$", description="优化器类型")
    lrSchedulerType: str = Field("cosine", pattern="^(cosine|linear|polynomial)$", description="学习率调度")
    warmupRatio: float = Field(0.1, ge=0.0, le=1.0, description="预热比例")

    # 微调配置
    tunerType: str = Field("lora", pattern="^(full|lora|qlora|dora|galore)$", description="微调方法")
    loraR: int = Field(16, ge=1, le=1024, description="LoRA rank")
    loraAlpha: int = Field(32, ge=1, le=2048, description="LoRA alpha")
    loraDropout: float = Field(0.1, ge=0.0, le=1.0, description="LoRA dropout")

    # 序列配置
    maxSequenceLength: int = Field(2048, ge=1, le=32768, description="最大序列长度")
    gradientAccumulationSteps: int = Field(1, ge=1, le=128, description="梯度累积步数")

    # 高级配置
    weightDecay: float = Field(0.01, ge=0.0, le=1.0, description="权重衰减")
    maxGradNorm: float = Field(1.0, ge=0.0, le=10.0, description="梯度裁剪")

    # 量化配置
    quantizationBits: Optional[int] = Field(None, pattern="^(4|8)$", description="量化位数")
    quantizationType: Optional[str] = Field(None, pattern="^(bnb|gptq|awq)$", description="量化类型")

    # 分布式配置
    distributed: bool = Field(False, description="是否使用分布式训练")
    numGpus: int = Field(1, ge=1, le=8, description="GPU数量")

    # 验证配置
    evaluationStrategy: str = Field("steps", pattern="^(no|steps|epoch)$", description="评估策略")
    evalSteps: int = Field(500, ge=1, description="评估步数")
    saveSteps: int = Field(500, ge=1, description="保存步数")
    saveTotalLimit: int = Field(3, ge=1, description="保存总限制")
    loadBestModelAtEnd: bool = Field(True, description="结束时加载最佳模型")


class ModelConfigurationRequest(BaseRequest):
    """模型配置请求"""
    modelId: str = Field(..., description="模型标识符")
    template: Optional[str] = Field(None, description="模板类型")
    format: str = Field("json", pattern="^(json|yaml)$", description="输出格式")


class ModelValidationRequest(BaseRequest):
    """模型配置验证请求"""
    modelConfiguration: 'ModelConfiguration' = Field(..., description="模型配置")


class ModelConfiguration(BaseModel):
    """模型配置"""
    modelId: str = Field(..., description="模型标识符")
    modelName: str = Field(..., description="模型名称")
    modelType: str = Field(..., description="模型类型")
    template: str = Field(..., description="对话模板")
    templateConfig: Dict = Field(default_factory=dict, description="模板配置")
    supportedTuners: List[str] = Field(default_factory=list, description="支持的微调方法")
    quantizationOptions: List[str] = Field(default_factory=list, description="量化选项")
    hardwareRequirements: 'HardwareRequirements' = Field(..., description="硬件要求")
    validationRules: List['ValidationRule'] = Field(default_factory=list, description="验证规则")


class HardwareRequirements(BaseModel):
    """硬件要求"""
    minMemoryGB: float = Field(..., ge=0.0, description="最小内存需求(GB)")
    recommendedGPUs: List[str] = Field(default_factory=list, description="推荐GPU")
    minVRAMGB: float = Field(..., ge=0.0, description="最小显存需求(GB)")


class ValidationRule(BaseModel):
    """验证规则"""
    parameter: str = Field(..., description="参数名称")
    condition: str = Field(..., description="验证条件")
    message: str = Field(..., description="错误消息")


class MonitoringSubscribeRequest(BaseRequest):
    """监控订阅请求"""
    jobId: str = Field(..., description="训练任务ID")
    eventType: Optional[List[str]] = Field(None, description="事件类型过滤")
    lastEventId: Optional[str] = Field(None, description="最后事件ID")


class ResourceQueryRequest(BaseRequest):
    """资源查询请求"""
    resourceType: Optional[str] = Field(None, pattern="^(gpu|cpu|memory|disk)$", description="资源类型")
    interval: int = Field(5, ge=1, le=300, description="查询间隔(秒)")
    duration: int = Field(60, ge=1, le=3600, description="查询持续时间(秒)")


class TrainingControlRequest(BaseRequest):
    """训练控制请求"""
    action: str = Field(..., pattern="^(pause|resume|stop)$", description="控制动作")
    reason: Optional[str] = Field(None, description="操作原因")
    force: bool = Field(False, description="是否强制执行")


class TrainingUpdateRequest(BaseRequest):
    """训练更新请求"""
    learningRate: Optional[float] = Field(None, ge=1e-6, le=1.0)
    batchSize: Optional[int] = Field(None, ge=1, le=256)
    maxSequenceLength: Optional[int] = Field(None, ge=1, le=32768)
    schedulerParams: Optional[Dict] = Field(None, description="调度器参数")


class ExportRequest(BaseRequest):
    """模型导出请求"""
    modelPath: str = Field(..., description="模型路径")
    exportFormat: str = Field(..., pattern="^(pytorch|onnx|tensorrt|awq|gptq)$", description="导出格式")
    quantizationBits: Optional[int] = Field(None, pattern="^(4|8)$", description="量化位数")
    outputPath: str = Field(..., description="输出路径")
    compression: bool = Field(False, description="是否压缩")


class DatasetProcessRequest(BaseRequest):
    """数据集处理请求"""
    datasetPath: str = Field(..., description="数据集路径")
    outputFormat: str = Field("swift", pattern="^(swift|alpaca|sharegpt)$", description="输出格式")
    splitRatio: float = Field(0.1, ge=0.0, le=1.0, description="验证集比例")
    maxSamples: Optional[int] = Field(None, ge=1, description="最大样本数")
    shuffle: bool = Field(True, description="是否打乱")


# 避免前向引用错误（Pydantic v2）
TrainingParameters.model_rebuild()
ModelConfiguration.model_rebuild()
TrainingJobRequest.model_rebuild()
ModelValidationRequest.model_rebuild()
