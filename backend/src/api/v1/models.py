# 模型API路由
"""
MS-SWIFT 训练平台模型API路由
提供模型配置、验证、模板查询等功能
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from ...models.requests import ModelConfigurationRequest, ModelValidationRequest
from ...models.responses import (
    ModelConfigurationResponse, ModelTemplateResponse, ModelValidationResponse,
    AvailableModelsResponse, AvailableDatasetsResponse
)
from ...services.model_service import ModelService
from ...utils.logging import get_logger, log_api_request
from ...utils.config import get_settings

router = APIRouter()
logger = get_logger(__name__)
settings = get_settings()

# 依赖注入
async def get_model_service() -> ModelService:
    """获取模型服务实例"""
    # 这里应该从应用状态中获取
    # 简化实现，实际应该在main.py中注入
    from ...main import model_service
    if model_service is None:
        raise HTTPException(status_code=503, detail="模型服务不可用")
    return model_service


@router.get("/", response_model=AvailableModelsResponse, summary="获取可用模型")
async def get_available_models(
    search: Optional[str] = Query(None, description="搜索关键词"),
    model_type: Optional[str] = Query(None, pattern="^(causal_lm|seq2seq|embedding)$", description="模型类型"),
    service: ModelService = Depends(get_model_service)
):
    """获取所有可用的模型列表"""
    start_time = asyncio.get_event_loop().time() if 'asyncio' in globals() else 0

    try:
        # 记录API请求
        log_api_request("GET", "/api/v1/models/", duration=None)

        response = await service.get_available_models()

        # 应用过滤条件
        if search:
            search = search.lower()
            response.models = [
                model for model in response.models
                if search in model.modelName.lower() or search in model.modelId.lower()
            ]

        if model_type:
            response.models = [
                model for model in response.models
                if model.modelType == model_type
            ]

        # 记录API响应
        if 'asyncio' in globals():
            duration = asyncio.get_event_loop().time() - start_time
            log_api_request("GET", "/api/v1/models/", duration=duration)

        logger.info(f"获取可用模型成功，数量: {len(response.models)}")
        return response

    except Exception as e:
        logger.error(f"获取可用模型失败: {e}")
        raise HTTPException(status_code=500, detail="获取可用模型失败")


@router.get("/datasets", response_model=AvailableDatasetsResponse, summary="获取可用数据集")
async def get_available_datasets(
    dataset_type: Optional[str] = Query(None, pattern="^(sft|rlhf|pretrain)$", description="数据集类型"),
    language: Optional[str] = Query(None, description="语言过滤"),
    service: ModelService = Depends(get_model_service)
):
    """获取所有可用的数据集列表"""
    try:
        response = await service.get_available_datasets()

        # 应用过滤条件
        if dataset_type:
            response.datasets = [
                dataset for dataset in response.datasets
                if dataset.datasetType == dataset_type
            ]

        if language:
            language = language.lower()
            response.datasets = [
                dataset for dataset in response.datasets
                if language in [lang.lower() for lang in dataset.languages]
            ]

        logger.info(f"获取可用数据集成功，数量: {len(response.datasets)}")
        return response

    except Exception as e:
        logger.error(f"获取可用数据集失败: {e}")
        raise HTTPException(status_code=500, detail="获取可用数据集失败")


@router.get("/{model_id}/config", response_model=ModelConfigurationResponse, summary="获取模型配置")
async def get_model_configuration(
    model_id: str,
    template: Optional[str] = Query(None, description="指定模板类型"),
    format: str = Query("json", pattern="^(json|yaml)$", description="输出格式"),
    service: ModelService = Depends(get_model_service)
):
    """获取指定模型的详细配置信息"""
    try:
        request = ModelConfigurationRequest(
            modelId=model_id,
            template=template,
            format=format
        )

        response = await service.get_model_configuration(request)

        logger.info(f"获取模型配置成功: {model_id}")
        return response

    except ValueError as e:
        logger.error(f"获取模型配置失败 {model_id}: {e}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"获取模型配置失败 {model_id}: {e}")
        raise HTTPException(status_code=500, detail="获取模型配置失败")


@router.get("/templates", response_model=ModelTemplateResponse, summary="获取模型模板")
async def get_model_templates(
    model_id: Optional[str] = Query(None, description="过滤特定模型的模板"),
    service: ModelService = Depends(get_model_service)
):
    """获取可用的模型模板列表"""
    try:
        response = await service.get_model_templates(model_id)

        logger.info(f"获取模型模板成功，数量: {len(response.templates)}")
        return response

    except Exception as e:
        logger.error(f"获取模型模板失败: {e}")
        raise HTTPException(status_code=500, detail="获取模型模板失败")


@router.get("/templates/{template_id}", summary="获取特定模板详情")
async def get_template_details(
    template_id: str,
    service: ModelService = Depends(get_model_service)
):
    """获取指定模板的详细信息"""
    try:
        # 获取所有模板
        all_templates = await service._get_all_templates()

        # 查找指定模板
        template = None
        for tmpl in all_templates:
            if tmpl.templateId == template_id:
                template = tmpl
                break

        if not template:
            raise HTTPException(status_code=404, detail=f"模板不存在: {template_id}")

        logger.info(f"获取模板详情成功: {template_id}")
        return {
            "success": True,
            "message": "获取模板详情成功",
            "template": template
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取模板详情失败 {template_id}: {e}")
        raise HTTPException(status_code=500, detail="获取模板详情失败")


@router.post("/validate", response_model=ModelValidationResponse, summary="验证模型配置")
async def validate_model_configuration(
    request: ModelValidationRequest,
    service: ModelService = Depends(get_model_service)
):
    """验证模型配置的正确性"""
    try:
        response = await service.validate_model_configuration(request)

        logger.info(
            f"模型配置验证完成: {request.modelConfiguration.modelId}, "
            f"有效: {response.isValid}, 错误: {len(response.errors)}"
        )
        return response

    except Exception as e:
        logger.error(f"验证模型配置失败: {e}")
        raise HTTPException(status_code=500, detail="验证模型配置失败")


@router.get("/{model_id}/hardware", summary="获取模型硬件需求")
async def get_model_hardware_requirements(
    model_id: str,
    service: ModelService = Depends(get_model_service)
):
    """获取指定模型的硬件需求信息"""
    try:
        # 获取模型配置
        request = ModelConfigurationRequest(modelId=model_id)
        config_response = await service.get_model_configuration(request)
        config = config_response.configuration

        hardware_info = {
            "modelId": model_id,
            "hardwareRequirements": config.get("hardwareRequirements", {}),
            "recommendedSetup": {
                "minimum": {
                    "gpu": f"RTX 3060 ({config.get('hardwareRequirements', {}).get('minVRAMGB', 8)}GB VRAM)",
                    "memory": f"{config.get('hardwareRequirements', {}).get('minMemoryGB', 16)}GB RAM",
                    "storage": "50GB SSD"
                },
                "recommended": {
                    "gpu": f"RTX 4090 ({config.get('hardwareRequirements', {}).get('minVRAMGB', 24)}GB VRAM)",
                    "memory": f"{config.get('hardwareRequirements', {}).get('minMemoryGB', 32)}GB RAM",
                    "storage": "100GB SSD"
                },
                "optimal": {
                    "gpu": f"A100 ({config.get('hardwareRequirements', {}).get('minVRAMGB', 40)}GB VRAM)",
                    "memory": f"{config.get('hardwareRequirements', {}).get('minMemoryGB', 64)}GB RAM",
                    "storage": "200GB NVMe SSD"
                }
            },
            "trainingTime": {
                "1gpu_hours": {
                    "1B": "2-4 hours",
                    "7B": "8-16 hours",
                    "13B": "16-32 hours",
                    "70B": "80-160 hours"
                },
                "4gpu_hours": {
                    "1B": "0.5-1 hours",
                    "7B": "2-4 hours",
                    "13B": "4-8 hours",
                    "70B": "20-40 hours"
                }
            }
        }

        logger.info(f"获取模型硬件需求成功: {model_id}")
        return {
            "success": True,
            "message": "获取模型硬件需求成功",
            "hardwareInfo": hardware_info
        }

    except ValueError as e:
        logger.error(f"获取模型硬件需求失败 {model_id}: {e}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"获取模型硬件需求失败 {model_id}: {e}")
        raise HTTPException(status_code=500, detail="获取模型硬件需求失败")


@router.get("/{model_id}/tuning-guide", summary="获取模型微调指南")
async def get_model_tuning_guide(
    model_id: str,
    tuning_type: str = Query("lora", pattern="^(lora|qlora|full)$", description="微调类型"),
    service: ModelService = Depends(get_model_service)
):
    """获取指定模型的微调指南"""
    try:
        # 获取模型信息
        models_response = await service.get_available_models()
        model_info = None
        for model in models_response.models:
            if model.modelId == model_id:
                model_info = model
                break

        if not model_info:
            raise HTTPException(status_code=404, detail=f"模型不存在: {model_id}")

        # 生成微调指南
        guide = {
            "modelId": model_id,
            "modelName": model_info.modelName,
            "tuningType": tuning_type,
            "parameters": {
                "recommended": {
                    "learning_rate": "5e-5",
                    "batch_size": "2-4",
                    "epochs": "3-5",
                    "max_length": "2048",
                    "warmup_ratio": "0.1"
                },
                "advanced": {
                    "weight_decay": "0.01",
                    "gradient_checkpointing": True,
                    "fp16": True,
                    "dataloader_num_workers": 4
                }
            },
            "loRASettings": {
                "r": 16,
                "alpha": 32,
                "dropout": 0.1,
                "target_modules": [
                    "q_proj", "k_proj", "v_proj", "o_proj",
                    "gate_proj", "up_proj", "down_proj"
                ]
            } if tuning_type in ["lora", "qlora"] else None,
            "quantization": {
                "supported": model_info.quantizationOptions,
                "recommended": {
                    "training": "bnb4" if tuning_type == "qlora" else "none",
                    "inference": "awq4" if "awq4" in model_info.quantizationOptions else "gptq4"
                }
            },
            "dataset": {
                "recommendedSize": {
                    "1B": "1K-10K examples",
                    "7B": "10K-100K examples",
                    "13B": "50K-500K examples",
                    "70B": "100K-1M examples"
                },
                "formats": ["alpaca", "sharegpt", "conversation"],
                "quality": "high-quality, diverse, instruction-following"
            },
            "troubleshooting": [
                {
                    "issue": "训练损失不下降",
                    "solution": "检查学习率设置，尝试降低到1e-5",
                    "priority": "high"
                },
                {
                    "issue": "GPU内存不足",
                    "solution": "减少batch_size或启用gradient_checkpointing",
                    "priority": "medium"
                },
                {
                    "issue": "过拟合",
                    "solution": "增加dropout或使用早停机制",
                    "priority": "medium"
                }
            ]
        }

        logger.info(f"获取模型微调指南成功: {model_id}, 类型: {tuning_type}")
        return {
            "success": True,
            "message": "获取模型微调指南成功",
            "tuningGuide": guide
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取模型微调指南失败 {model_id}: {e}")
        raise HTTPException(status_code=500, detail="获取模型微调指南失败")
