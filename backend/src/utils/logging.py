# 日志配置
"""
MS-SWIFT 后端日志配置
支持结构化日志、文件输出和性能监控
"""

import logging
import logging.handlers
import sys
import time
from pathlib import Path
from typing import Any, Dict

import coloredlogs


class StructuredFormatter(logging.Formatter):
    """结构化日志格式化器"""

    def format(self, record: logging.LogRecord) -> str:
        """格式化日志记录"""
        # 基础信息
        log_data = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(record.created)),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # 添加异常信息
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # 添加额外字段
        if hasattr(record, "training_id"):
            log_data["training_id"] = record.training_id

        if hasattr(record, "user_id"):
            log_data["user_id"] = record.user_id

        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id

        if hasattr(record, "duration"):
            log_data["duration"] = record.duration

        # 转换为JSON格式
        try:
            import json
            return json.dumps(log_data, ensure_ascii=False)
        except ImportError:
            # 如果没有json，使用简单格式
            return (
                f"[{log_data['timestamp']}] "
                f"{log_data['level']} "
                f"{log_data['logger']}: "
                f"{log_data['message']}"
            )


class ColoredFormatter(coloredlogs.ColoredFormatter):
    """彩色日志格式化器"""

    def __init__(self, fmt: str = None, datefmt: str = None):
        if fmt is None:
            fmt = (
                "%(asctime)s "
                "%(levelname)s "
                "[%(name)s] "
                "[%(funcName)s:%(lineno)d] "
                "%(message)s"
            )
        if datefmt is None:
            datefmt = "%Y-%m-%d %H:%M:%S"

        super().__init__(fmt=fmt, datefmt=datefmt)


class TrainingLoggerAdapter(logging.LoggerAdapter):
    """训练日志适配器"""

    def process(self, msg: Any, kwargs: Dict) -> tuple:
        """处理日志消息"""
        # 添加训练相关上下文
        if hasattr(self, "training_id"):
            kwargs.setdefault("extra", {})["training_id"] = self.training_id

        if hasattr(self, "user_id"):
            kwargs.setdefault("extra", {})["user_id"] = self.user_id

        return msg, kwargs


class PerformanceLogger:
    """性能日志记录器"""

    def __init__(self, logger: logging.Logger):
        self.logger = logger
        self.start_time = None

    def start(self, operation: str, **context):
        """开始性能计时"""
        self.start_time = time.time()
        self.operation = operation
        self.context = context

        extra = {"operation": operation, **context}
        self.logger.info(f"开始执行: {operation}", extra=extra)

    def end(self, **additional_context):
        """结束性能计时"""
        if self.start_time is None:
            return

        duration = time.time() - self.start_time

        context = {**self.context, **additional_context}
        extra = {
            "operation": self.operation,
            "duration": duration,
            **context
        }

        self.logger.info(
            f"完成执行: {self.operation} (耗时: {duration:.2f}秒)",
            extra=extra
        )

        self.start_time = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            self.end()
        else:
            self.end(error=str(exc_type.__name__))


def setup_logging(
    level: str = "INFO",
    log_file: str = None,
    structured: bool = False,
    enable_colors: bool = True
) -> None:
    """设置日志配置"""

    # 设置根日志级别
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper()))

    # 清除现有处理器
    root_logger.handlers.clear()

    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)

    if structured:
        console_formatter = StructuredFormatter()
    else:
        console_formatter = ColoredFormatter()

    console_handler.setFormatter(console_formatter)
    console_handler.setLevel(getattr(logging, level.upper()))
    root_logger.addHandler(console_handler)

    # 文件处理器（如果指定）
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        # 使用轮转文件处理器
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=50 * 1024 * 1024,  # 50MB
            backupCount=5,
            encoding='utf-8'
        )

        if structured:
            file_formatter = StructuredFormatter()
        else:
            file_formatter = logging.Formatter(
                "%(asctime)s %(levelname)s [%(name)s] "
                "[%(funcName)s:%(lineno)d] %(message)s"
            )

        file_handler.setFormatter(file_formatter)
        file_handler.setLevel(getattr(logging, level.upper()))
        root_logger.addHandler(file_handler)

    # 设置第三方库日志级别
    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("fastapi").setLevel(logging.INFO)
    logging.getLogger("sqlalchemy").setLevel(logging.WARNING)
    logging.getLogger("redis").setLevel(logging.WARNING)

    if not structured and enable_colors:
        # 安装coloredlogs
        coloredlogs.install(
            level=getattr(logging, level.upper()),
            fmt=(
                "%(asctime)s "
                "%(levelname)s "
                "[%(name)s] "
                "[%(funcName)s:%(lineno)d] "
                "%(message)s"
            ),
            datefmt="%Y-%m-%d %H:%M:%S"
        )


def get_logger(name: str, training_id: str = None, user_id: str = None) -> logging.Logger:
    """获取日志记录器"""
    logger = logging.getLogger(name)

    # 如果需要训练上下文，使用适配器
    if training_id or user_id:
        adapter = TrainingLoggerAdapter(logger, {
            "training_id": training_id,
            "user_id": user_id
        })
        return adapter

    return logger


def log_performance(logger: logging.Logger, operation: str):
    """性能日志装饰器"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            perf_logger = PerformanceLogger(logger)
            with perf_logger:
                result = func(*args, **kwargs)
            return result
        return wrapper
    return decorator


# 训练专用日志
def get_training_logger(training_id: str) -> logging.Logger:
    """获取训练专用日志记录器"""
    logger_name = f"training.{training_id}"
    return get_logger(logger_name, training_id=training_id)


# API请求日志
def log_api_request(
    method: str,
    path: str,
    user_id: str = None,
    request_id: str = None,
    duration: float = None
):
    """记录API请求日志"""
    logger = get_logger("api.requests")

    extra = {
        "method": method,
        "path": path,
        "user_id": user_id,
        "request_id": request_id,
        "duration": duration
    }

    logger.info(
        f"API请求: {method} {path}",
        extra=extra
    )


# 错误日志
def log_error(
    error: Exception,
    context: Dict[str, Any] = None,
    logger: logging.Logger = None
):
    """记录错误日志"""
    if logger is None:
        logger = get_logger("error")

    extra = {
        "error_type": type(error).__name__,
        "error_message": str(error),
        "context": context or {}
    }

    logger.error(
        f"发生错误: {type(error).__name__}: {error}",
        extra=extra,
        exc_info=True
    )


# 性能监控日志
def log_performance_metric(
    metric_name: str,
    value: float,
    unit: str = "ms",
    context: Dict[str, Any] = None
):
    """记录性能指标"""
    logger = get_logger("performance.metrics")

    extra = {
        "metric_name": metric_name,
        "value": value,
        "unit": unit,
        "context": context or {}
    }

    logger.info(
        f"性能指标: {metric_name} = {value}{unit}",
        extra=extra
    )