# 配置管理
"""
MS-SWIFT 后端配置管理
支持环境变量、配置文件和默认值
"""

import os
from functools import lru_cache
from typing import List, Optional
import json

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用配置类"""

    # 服务器配置
    HOST: str = Field(default="0.0.0.0", env="HOST")
    PORT: int = Field(default=8000, env="PORT")
    DEBUG: bool = Field(default=False, env="DEBUG")

    # Redis 配置
    REDIS_URL: str = Field(default="redis://localhost:6379", env="REDIS_URL")
    REDIS_DB: int = Field(default=0, env="REDIS_DB")

    # 数据库配置
    DATABASE_URL: str = Field(
        default="sqlite:///./swift_backend.db",
        env="DATABASE_URL"
    )

    # 训练配置
    MAX_CONCURRENT_TRAININGS: int = Field(default=4, env="MAX_CONCURRENT_TRAININGS")
    TRAINING_TIMEOUT: int = Field(default=86400, env="TRAINING_TIMEOUT")  # 24小时

    # 模型配置
    DEFAULT_MODEL_CACHE_DIR: str = Field(
        default="./cache/models",
        env="MODEL_CACHE_DIR"
    )
    DEFAULT_DATASET_CACHE_DIR: str = Field(
        default="./cache/datasets",
        env="DATASET_CACHE_DIR"
    )

    # 日志配置
    LOG_LEVEL: str = Field(default="INFO", env="LOG_LEVEL")
    LOG_FILE: Optional[str] = Field(default=None, env="LOG_FILE")

    # 安全配置
    SECRET_KEY: str = Field(
        default="your-secret-key-change-in-production",
        env="SECRET_KEY"
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")

    # CORS 配置
    ALLOWED_ORIGINS: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000", env="ALLOWED_ORIGINS"
    )

    @classmethod
    def _parse_origins(cls, v: str):
        s = (v or "").strip()
        if not s:
            return ["http://localhost:3000", "http://127.0.0.1:3000"]
        try:
            if s.startswith("["):
                return json.loads(s)
        except Exception:
            pass
        return [i.strip() for i in s.split(",") if i.strip()]

    def allowed_origins_list(self) -> List[str]:
        return Settings._parse_origins(self.ALLOWED_ORIGINS)

    # Swift 框架路径配置
    SWIFT_PROJECT_ROOT: str = Field(
        default="..",
        env="SWIFT_PROJECT_ROOT"
    )

    # 监控配置
    METRICS_ENABLED: bool = Field(default=True, env="METRICS_ENABLED")
    METRICS_PORT: int = Field(default=9090, env="METRICS_PORT")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()


# 环境配置常量
class Environment:
    """环境配置常量"""

    DEVELOPMENT = "development"
    PRODUCTION = "production"
    TESTING = "testing"

    @staticmethod
    def get_current() -> str:
        """获取当前环境"""
        return os.getenv("ENVIRONMENT", Environment.DEVELOPMENT)

    @staticmethod
    def is_development() -> bool:
        """是否为开发环境"""
        return Environment.get_current() == Environment.DEVELOPMENT

    @staticmethod
    def is_production() -> bool:
        """是否为生产环境"""
        return Environment.get_current() == Environment.PRODUCTION

    @staticmethod
    def is_testing() -> bool:
        """是否为测试环境"""
        return Environment.get_current() == Environment.TESTING


# Swift 配置映射
class SwiftConfig:
    """Swift 框架配置映射"""

    @staticmethod
    def get_default_training_config() -> dict:
        """获取默认训练配置"""
        return {
            "model_name_or_path": "Qwen/Qwen2.5-7B-Instruct",
            "dataset": "ms-swift/alpaca-zh",
            "train_type": "lora",
            "learning_rate": 5e-5,
            "per_device_train_batch_size": 2,
            "gradient_accumulation_steps": 8,
            "num_train_epochs": 3,
            "lr_scheduler_type": "cosine",
            "warmup_ratio": 0.1,
            "logging_steps": 10,
            "save_steps": 500,
            "eval_steps": 500,
            "evaluation_strategy": "steps",
            "save_total_limit": 3,
            "load_best_model_at_end": True,
            "metric_for_best_model": "eval_loss",
            "greater_is_better": False,
            "ddp_find_unused_parameters": False,
            "gradient_checkpointing": True,
            "use_liger_kernel": False,
            "sft_type": "lora",
            "tuner_backend": "peft",
            "template_type": "qwen",
            "quant_method": None,
            "max_new_tokens": 2048,
            "temperature": 0.7,
            "top_p": 0.9,
            "repetition_penalty": 1.05,
        }

    @staticmethod
    def get_supported_models() -> List[dict]:
        """获取支持的模型列表"""
        return [
            {
                "id": "qwen2.5-7b-instruct",
                "name": "Qwen2.5-7B-Instruct",
                "path": "Qwen/Qwen2.5-7B-Instruct",
                "type": "causal_lm",
                "template": "qwen",
                "size": "7B",
                "memory_gb": 14,
                "quantization": ["bnb4", "gptq4", "awq4"],
                "tuning_methods": ["lora", "qlora", "full"]
            },
            {
                "id": "qwen2.5-1.5b-instruct",
                "name": "Qwen2.5-1.5B-Instruct",
                "path": "Qwen/Qwen2.5-1.5B-Instruct",
                "type": "causal_lm",
                "template": "qwen",
                "size": "1.5B",
                "memory_gb": 4,
                "quantization": ["bnb4", "gptq4", "awq4"],
                "tuning_methods": ["lora", "qlora", "full"]
            },
            {
                "id": "qwen2.5-0.5b-instruct",
                "name": "Qwen2.5-0.5B-Instruct",
                "path": "Qwen/Qwen2.5-0.5B-Instruct",
                "type": "causal_lm",
                "template": "qwen",
                "size": "0.5B",
                "memory_gb": 2,
                "quantization": ["bnb4", "gptq4", "awq4"],
                "tuning_methods": ["lora", "qlora", "full"]
            },
        ]

    @staticmethod
    def get_supported_datasets() -> List[dict]:
        """获取支持的数据集列表"""
        return [
            {
                "id": "alpaca-zh",
                "name": "Alpaca中文数据集",
                "path": "ms-swift/alpaca-zh",
                "type": "sft",
                "format": "alpaca",
                "samples": 50000,
                "description": "中文指令微调数据集"
            },
            {
                "id": "alpaca-en",
                "name": "Alpaca英文数据集",
                "path": "ms-swift/alpaca-en",
                "type": "sft",
                "format": "alpaca",
                "samples": 52000,
                "description": "英文指令微调数据集"
            },
            {
                "id": "sharegpt-zh",
                "name": "ShareGPT中文数据集",
                "path": "ms-swift/sharegpt-zh",
                "type": "sft",
                "format": "sharegpt",
                "samples": 100000,
                "description": "中文多轮对话数据集"
            }
        ]


# 训练参数验证
class TrainingConfigValidator:
    """训练配置验证器"""

    @staticmethod
    def validate_config(config: dict) -> tuple[bool, List[str]]:
        errors = []

        if "model_name_or_path" in config or "dataset" in config or "train_type" in config:
            required_fields = ["model_name_or_path", "dataset", "train_type"]
            for field in required_fields:
                if field not in config:
                    errors.append(f"缺少必需参数: {field}")

            if "learning_rate" in config:
                lr = config["learning_rate"]
                if not isinstance(lr, (int, float)) or lr <= 0:
                    errors.append("学习率必须为正数")

            if "per_device_train_batch_size" in config:
                batch_size = config["per_device_train_batch_size"]
                if not isinstance(batch_size, int) or batch_size <= 0:
                    errors.append("批大小必须为正整数")

            if "num_train_epochs" in config:
                epochs = config["num_train_epochs"]
                if not isinstance(epochs, (int, float)) or epochs <= 0:
                    errors.append("训练轮数必须为正数")

            if "model_name_or_path" in config:
                model_path = config["model_name_or_path"]
                if not isinstance(model_path, str) or not model_path.strip():
                    errors.append("模型路径不能为空")

        else:
            if not isinstance(config.get("modelId"), str) or not config.get("modelId", "").strip():
                errors.append("模型ID不能为空")
            if not isinstance(config.get("datasetId"), str) or not config.get("datasetId", "").strip():
                errors.append("数据集ID不能为空")
            tp = config.get("trainingParameters") or {}
            if not isinstance(tp, dict):
                errors.append("训练参数格式错误")
            else:
                lr = tp.get("learningRate")
                if lr is not None and (not isinstance(lr, (int, float)) or lr <= 0):
                    errors.append("学习率必须为正数")
                bs = tp.get("batchSize")
                if bs is not None and (not isinstance(bs, int) or bs <= 0):
                    errors.append("批大小必须为正整数")
                epochs = tp.get("epochs")
                if epochs is not None and (not isinstance(epochs, int) or epochs <= 0):
                    errors.append("训练轮数必须为正整数")

        return len(errors) == 0, errors
