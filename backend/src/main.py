# MS-SWIFT 后端 FastAPI 应用
"""
MS-SWIFT 训练平台后端服务
提供基于 FastAPI 的异步训练服务API，与现有 Swift 训练器集成
"""

import asyncio
import logging
import uuid
from contextlib import asynccontextmanager
from typing import Dict, List, Optional

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from .api.v1 import training, models, monitoring
from .services.training_service import TrainingService
from .services.model_service import ModelService
from .utils.logging import setup_logging
from .utils.config import get_settings

# 配置日志
setup_logging()
logger = logging.getLogger(__name__)

# 全局服务实例
training_service: Optional[TrainingService] = None
model_service: Optional[ModelService] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global training_service, model_service

    logger.info("启动 MS-SWIFT 后端服务...")

    try:
        # 初始化核心服务
        training_service = TrainingService()
        model_service = ModelService()

        # 启动后台任务
        asyncio.create_task(training_service.background_monitor())

        logger.info("MS-SWIFT 后端服务启动成功")
        yield

    except Exception as e:
        logger.error(f"服务启动失败: {e}")
        raise
    finally:
        logger.info("正在关闭 MS-SWIFT 后端服务...")
        if training_service:
            await training_service.shutdown()
        logger.info("MS-SWIFT 后端服务已关闭")


# 创建 FastAPI 应用实例
app = FastAPI(
    title="MS-SWIFT Training API",
    description="企业级AI训练平台API - 基于 Swift 框架的训练服务",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# 添加中间件
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)


# 健康检查端点
@app.get("/health")
async def health_check():
    """系统健康检查"""
    return {
        "status": "healthy",
        "timestamp": asyncio.get_event_loop().time(),
        "version": "1.0.0",
        "services": {
            "training": training_service is not None and training_service.is_healthy(),
            "models": model_service is not None and model_service.is_healthy(),
        }
    }


@app.get("/")
async def root():
    """根路径信息"""
    return {
        "message": "MS-SWIFT Training API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


# 注册 API 路由
app.include_router(
    training.router,
    prefix="/api/v1/training",
    tags=["训练服务"]
)

app.include_router(
    models.router,
    prefix="/api/v1/models",
    tags=["模型服务"]
)

app.include_router(
    monitoring.router,
    prefix="/api/v1/monitoring",
    tags=["监控服务"]
)


# 异常处理器
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"全局异常: {exc}", exc_info=True)
    return HTTPException(
        status_code=500,
        detail={
            "error": "内部服务器错误",
            "message": str(exc),
            "type": type(exc).__name__
        }
    )


# 开发环境启动
if __name__ == "__main__":
    settings = get_settings()
    uvicorn.run(
        "backend.src.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
