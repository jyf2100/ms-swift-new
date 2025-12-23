# 模型服务
"""
MS-SWIFT 模型服务实现
提供模型配置管理、验证和元数据查询功能
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any

from ..models.requests import ModelConfigurationRequest, ModelValidationRequest
from ..models.responses import (
    ModelConfigurationResponse, ModelTemplateResponse, ModelTemplate,
    ModelValidationResponse, ValidationError, AvailableModelsResponse,
    ModelInfo, AvailableDatasetsResponse, DatasetInfo
)
from ..utils.config import SwiftConfig, get_settings
from ..utils.logging import get_logger, log_performance

logger = get_logger(__name__)


class ModelService:
    """模型服务"""

    def __init__(self):
        self.settings = get_settings()
        self.logger = get_logger(__name__)

        # 初始化支持的模型和数据集
        self.supported_models = SwiftConfig.get_supported_models()
        self.supported_datasets = SwiftConfig.get_supported_datasets()

        # 模型模板缓存
        self.templates_cache: Dict[str, List[ModelTemplate]] = {}
        self.is_initialized = False

    def is_healthy(self) -> bool:
        """检查服务健康状态"""
        try:
            # 检查配置是否加载
            return len(self.supported_models) > 0 and len(self.supported_datasets) > 0
        except Exception:
            return False

    async def initialize(self):
        """异步初始化服务"""
        if self.is_initialized:
            return

        self.logger.info("初始化模型服务...")

        # 加载模型模板
        await self._load_model_templates()

        # 验证模型路径可用性
        await self._validate_model_paths()

        self.is_initialized = True
        self.logger.info("模型服务初始化完成")

    async def get_model_configuration(
        self,
        request: ModelConfigurationRequest
    ) -> ModelConfigurationResponse:
        """获取指定模型的详细配置"""
        await self.initialize()

        try:
            # 查找模型
            model_info = None
            for model in self.supported_models:
                if model["id"] == request.modelId:
                    model_info = model
                    break

            if not model_info:
                raise ValueError(f"模型不存在: {request.modelId}")

            # 构建模型配置
            config = await self._build_model_config(
                model_info,
                request.template,
                request.format
            )

            # 应用模板定制
            if request.template:
                config = await self._apply_template_customization(
                    config,
                    request.template
                )

            self.logger.info(f"获取模型配置成功: {request.modelId}")

            return ModelConfigurationResponse(
                success=True,
                message="获取模型配置成功",
                configuration=config,
                format=request.format
            )

        except Exception as e:
            self.logger.error(f"获取模型配置失败 {request.modelId}: {e}")
            raise

    async def get_model_templates(
        self,
        model_id: Optional[str] = None
    ) -> ModelTemplateResponse:
        """获取可用的模型模板"""
        await self.initialize()

        try:
            templates = []

            # 获取所有可用模板
            all_templates = await self._get_all_templates()

            # 过滤特定模型的模板
            if model_id:
                model_info = None
                for model in self.supported_models:
                    if model["id"] == model_id:
                        model_info = model
                        break

                if model_info:
                    # 根据模型类型过滤模板
                    model_type = model_info.get("template", "default")
                    templates = [
                        t for t in all_templates
                        if model_type in t.supportedModels or "all" in t.supportedModels
                    ]
                else:
                    templates = []
            else:
                templates = all_templates

            self.logger.info(f"获取模型模板成功，数量: {len(templates)}")

            return ModelTemplateResponse(
                success=True,
                message="获取模型模板成功",
                templates=templates
            )

        except Exception as e:
            self.logger.error(f"获取模型模板失败: {e}")
            raise

    async def validate_model_configuration(
        self,
        request: ModelValidationRequest
    ) -> ModelValidationResponse:
        """验证模型配置"""
        await self.initialize()

        try:
            errors = []
            warnings = []

            config = request.modelConfiguration

            # 基础验证
            if not config.modelId:
                errors.append(ValidationError(
                    parameter="modelId",
                    message="模型ID不能为空",
                    value=None,
                    expected="有效的模型ID",
                    severity="error"
                ))

            if not config.template:
                errors.append(ValidationError(
                    parameter="template",
                    message="模板不能为空",
                    value=None,
                    expected="有效的模板名称",
                    severity="error"
                ))

            # 验证模型存在性
            if config.modelId:
                model_exists = any(
                    m["id"] == config.modelId
                    for m in self.supported_models
                )
                if not model_exists:
                    errors.append(ValidationError(
                        parameter="modelId",
                        message=f"模型不存在: {config.modelId}",
                        value=config.modelId,
                        expected="支持的模型ID",
                        severity="error"
                    ))

            # 验证模板
            if config.template:
                templates = await self._get_all_templates()
                template_exists = any(
                    t.templateId == config.template
                    for t in templates
                )
                if not template_exists:
                    errors.append(ValidationError(
                        parameter="template",
                        message=f"模板不存在: {config.template}",
                        value=config.template,
                        expected="支持的模板ID",
                        severity="error"
                    ))

            # 验证硬件要求
            if config.hardwareRequirements:
                hw_req = config.hardwareRequirements

                # 内存检查
                if hw_req.minMemoryGB <= 0:
                    errors.append(ValidationError(
                        parameter="minMemoryGB",
                        message="最小内存需求必须为正数",
                        value=hw_req.minMemoryGB,
                        expected="正数",
                        severity="error"
                    ))

                # VRAM检查
                if hw_req.minVRAMGB <= 0:
                    warnings.append("最小VRAM需求建议为正数")

            # 验证微调方法
            if config.supportedTuners:
                valid_tuners = ["full", "lora", "qlora", "dora", "galore"]
                for tuner in config.supportedTuners:
                    if tuner not in valid_tuners:
                        warnings.append(f"未知的微调方法: {tuner}")

            # 验证量化选项
            if config.quantizationOptions:
                valid_quant = ["bnb4", "bnb8", "gptq4", "gptq8", "awq4", "awq8"]
                for quant in config.quantizationOptions:
                    if quant not in valid_quant:
                        warnings.append(f"未知的量化选项: {quant}")

            # 验证验证规则
            for rule in config.validationRules:
                if not rule.parameter or not rule.condition:
                    errors.append(ValidationError(
                        parameter="validationRule",
                        message="验证规则必须包含parameter和condition",
                        value=rule.model_dump(),
                        expected="完整的验证规则",
                        severity="error"
                    ))

            is_valid = len(errors) == 0

            self.logger.info(
                f"模型配置验证完成: {config.modelId}, "
                f"有效: {is_valid}, 错误: {len(errors)}, 警告: {len(warnings)}"
            )

            return ModelValidationResponse(
                success=True,
                message="模型配置验证完成",
                isValid=is_valid,
                errors=errors,
                warnings=warnings
            )

        except Exception as e:
            self.logger.error(f"验证模型配置失败: {e}")
            raise

    async def get_available_models(self) -> AvailableModelsResponse:
        """获取所有可用的模型"""
        await self.initialize()

        try:
            models = []

            for model_data in self.supported_models:
                model_info = ModelInfo(
                    modelId=model_data["id"],
                    modelName=model_data["name"],
                    modelType=model_data.get("type", "causal_lm"),
                    template=model_data.get("template", "default"),
                    supportedTuners=model_data.get("tuning_methods", ["lora"]),
                    quantizationOptions=model_data.get("quantization", []),
                    size=model_data.get("size", "unknown"),
                    memoryRequirement=model_data.get("memory_gb", 0.0),
                    description=model_data.get("description", "")
                )
                models.append(model_info)

            self.logger.info(f"获取可用模型成功，数量: {len(models)}")

            return AvailableModelsResponse(
                success=True,
                message="获取可用模型成功",
                models=models
            )

        except Exception as e:
            self.logger.error(f"获取可用模型失败: {e}")
            raise

    async def get_available_datasets(self) -> AvailableDatasetsResponse:
        """获取所有可用的数据集"""
        await self.initialize()

        try:
            datasets = []

            for dataset_data in self.supported_datasets:
                dataset_info = DatasetInfo(
                    datasetId=dataset_data["id"],
                    datasetName=dataset_data["name"],
                    datasetType=dataset_data.get("type", "sft"),
                    samples=dataset_data.get("samples", 0),
                    validationSplit=0.1,  # 默认10%验证集
                    format=dataset_data.get("format", "alpaca"),
                    description=dataset_data.get("description", ""),
                    size=dataset_data.get("size", "unknown"),
                    languages=dataset_data.get("languages", ["zh", "en"])
                )
                datasets.append(dataset_info)

            self.logger.info(f"获取可用数据集成功，数量: {len(datasets)}")

            return AvailableDatasetsResponse(
                success=True,
                message="获取可用数据集成功",
                datasets=datasets
            )

        except Exception as e:
            self.logger.error(f"获取可用数据集失败: {e}")
            raise

    async def _load_model_templates(self):
        """加载模型模板"""
        self.logger.info("加载模型模板...")

        # 模板定义
        templates = [
            ModelTemplate(
                templateId="qwen",
                templateName="Qwen模板",
                description="通义千问模型对话模板",
                parameters={
                    "system_prompt": {"type": "string", "default": "你是一个有用的助手"},
                    "add_generation_prompt": {"type": "boolean", "default": True},
                    "max_length": {"type": "integer", "default": 2048}
                },
                defaultValues={
                    "system_prompt": "你是一个有用的助手",
                    "add_generation_prompt": True,
                    "max_length": 2048
                },
                supportedModels=["qwen", "qwen2", "qwen2.5"]
            ),
            ModelTemplate(
                templateId="chatml",
                templateName="ChatML模板",
                description="ChatML格式对话模板",
                parameters={
                    "system_prompt": {"type": "string", "default": ""},
                    "add_generation_prompt": {"type": "boolean", "default": True},
                    "max_length": {"type": "integer", "default": 2048}
                },
                defaultValues={
                    "system_prompt": "",
                    "add_generation_prompt": True,
                    "max_length": 2048
                },
                supportedModels=["all"]
            ),
            ModelTemplate(
                templateId="llama",
                templateName="LLaMA模板",
                description="LLaMA系列模型对话模板",
                parameters={
                    "system_prompt": {"type": "string", "default": ""},
                    "add_generation_prompt": {"type": "boolean", "default": True},
                    "max_length": {"type": "integer", "default": 2048},
                    "use_bos_token": {"type": "boolean", "default": False}
                },
                defaultValues={
                    "system_prompt": "",
                    "add_generation_prompt": True,
                    "max_length": 2048,
                    "use_bos_token": False
                },
                supportedModels=["llama", "llama2", "llama3"]
            ),
            ModelTemplate(
                templateId="internlm",
                templateName="InternLM模板",
                description="书生浦语模型对话模板",
                parameters={
                    "system_prompt": {"type": "string", "default": ""},
                    "add_generation_prompt": {"type": "boolean", "default": True},
                    "max_length": {"type": "integer", "default": 2048}
                },
                defaultValues={
                    "system_prompt": "",
                    "add_generation_prompt": True,
                    "max_length": 2048
                },
                supportedModels=["internlm", "internlm2"]
            ),
            ModelTemplate(
                templateId="glm",
                templateName="GLM模板",
                description="智谱AI模型对话模板",
                parameters={
                    "system_prompt": {"type": "string", "default": ""},
                    "add_generation_prompt": {"type": "boolean", "default": True},
                    "max_length": {"type": "integer", "default": 2048},
                    "user_role": {"type": "string", "default": "user"},
                    "assistant_role": {"type": "string", "default": "assistant"}
                },
                defaultValues={
                    "system_prompt": "",
                    "add_generation_prompt": True,
                    "max_length": 2048,
                    "user_role": "user",
                    "assistant_role": "assistant"
                },
                supportedModels=["glm", "glm2", "glm3", "glm4"]
            )
        ]

        self.templates_cache["all"] = templates
        self.logger.info(f"加载模型模板完成，数量: {len(templates)}")

    async def _validate_model_paths(self):
        """验证模型路径可用性"""
        self.logger.info("验证模型路径...")

        # 这里可以添加实际的模型路径验证逻辑
        # 例如检查HuggingFace缓存、本地模型文件等

        # 简化实现，假设所有模型路径都可用
        for model in self.supported_models:
            self.logger.debug(f"验证模型路径: {model['path']}")

        self.logger.info("模型路径验证完成")

    async def _build_model_config(
        self,
        model_info: Dict[str, Any],
        template: Optional[str],
        format_type: str
    ) -> Dict[str, Any]:
        """构建模型配置"""
        # 基础配置
        config = {
            "modelId": model_info["id"],
            "modelName": model_info["name"],
            "modelType": model_info.get("type", "causal_lm"),
            "template": template or model_info.get("template", "default"),
            "templateConfig": {},
            "supportedTuners": model_info.get("tuning_methods", ["lora"]),
            "quantizationOptions": model_info.get("quantization", []),
            "hardwareRequirements": {
                "minMemoryGB": model_info.get("memory_gb", 8.0),
                "recommendedGPUs": ["RTX 4090", "A100", "H100"],
                "minVRAMGB": model_info.get("memory_gb", 8.0)
            },
            "validationRules": [
                {
                    "parameter": "learning_rate",
                    "condition": "value > 0 and value <= 1",
                    "message": "学习率必须在(0, 1]范围内"
                },
                {
                    "parameter": "batch_size",
                    "condition": "value >= 1 and value <= 256",
                    "message": "批大小必须在[1, 256]范围内"
                },
                {
                    "parameter": "epochs",
                    "condition": "value >= 1 and value <= 100",
                    "message": "训练轮数必须在[1, 100]范围内"
                }
            ]
        }

        # 添加模板配置
        if template:
            templates = await self._get_all_templates()
            for tmpl in templates:
                if tmpl.templateId == template:
                    config["templateConfig"] = tmpl.defaultValues
                    break

        # 格式化输出
        if format_type == "yaml":
            # 这里可以添加YAML格式化逻辑
            pass

        return config

    async def _apply_template_customization(
        self,
        config: Dict[str, Any],
        template: str
    ) -> Dict[str, Any]:
        """应用模板定制"""
        # 这里可以添加模板特定的定制逻辑
        return config

    async def _get_all_templates(self) -> List[ModelTemplate]:
        """获取所有模板"""
        if "all" not in self.templates_cache:
            await self._load_model_templates()
        return self.templates_cache["all"]