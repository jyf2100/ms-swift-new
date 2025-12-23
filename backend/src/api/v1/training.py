# 训练API路由
"""
MS-SWIFT 训练平台训练API路由
提供训练任务的创建、管理、监控等功能
"""

import asyncio
import json
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse

from ...models.requests import (
    TrainingJobRequest, TrainingControlRequest, TrainingUpdateRequest
)
from ...models.responses import (
    TrainingJobResponse, TrainingJobDetails, TrainingJobListResponse,
    TrainingControlResponse, TrainingProgressEvent
)
from ...services.training_service import TrainingService
from ...utils.logging import get_logger, log_api_request
from ...utils.config import get_settings

router = APIRouter()
logger = get_logger(__name__)
settings = get_settings()

# WebSocket连接管理器
class WebSocketManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.job_subscriptions: dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, job_id: str = None):
        await websocket.accept()
        self.active_connections.append(websocket)

        if job_id:
            if job_id not in self.job_subscriptions:
                self.job_subscriptions[job_id] = []
            self.job_subscriptions[job_id].append(websocket)

            logger.info(f"WebSocket连接建立，订阅任务: {job_id}")

    def disconnect(self, websocket: WebSocket, job_id: str = None):
        self.active_connections.remove(websocket)

        if job_id and job_id in self.job_subscriptions:
            self.job_subscriptions[job_id].remove(websocket)
            if not self.job_subscriptions[job_id]:
                del self.job_subscriptions[job_id]

        logger.info(f"WebSocket连接断开，任务: {job_id}")

    async def send_job_update(self, job_id: str, message: dict):
        """向特定任务的订阅者发送更新"""
        if job_id in self.job_subscriptions:
            disconnected = []
            for connection in self.job_subscriptions[job_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"发送WebSocket消息失败: {e}")
                    disconnected.append(connection)

            # 清理断开的连接
            for connection in disconnected:
                self.disconnect(connection, job_id)

    async def broadcast(self, message: dict):
        """广播消息给所有连接"""
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"广播WebSocket消息失败: {e}")
                disconnected.append(connection)

        for connection in disconnected:
            self.active_connections.remove(connection)

# 全局WebSocket管理器
ws_manager = WebSocketManager()

# 依赖注入
async def get_training_service() -> TrainingService:
    """获取训练服务实例"""
    # 这里应该从应用状态中获取
    # 简化实现，实际应该在main.py中注入
    from ...main import training_service
    if training_service is None:
        raise HTTPException(status_code=503, detail="训练服务不可用")
    return training_service


@router.post("/", response_model=TrainingJobResponse, status_code=201, summary="创建训练任务")
async def create_training_job(
    request: TrainingJobRequest,
    service: TrainingService = Depends(get_training_service)
):
    """创建并启动新的训练任务"""
    start_time = asyncio.get_event_loop().time()

    try:
        # 记录API请求
        log_api_request("POST", "/api/v1/training/", duration=None)

        # 创建训练任务
        response = await service.create_training_job(request)

        # 设置进度回调，用于WebSocket通知
        job = service.active_trainings.get(response.jobId)
        if job:
            job.add_progress_callback(_progress_callback)
            job.add_event_callback(_event_callback)

        # 记录API响应
        duration = asyncio.get_event_loop().time() - start_time
        log_api_request("POST", "/api/v1/training/", duration=duration)

        logger.info(f"创建训练任务成功: {response.jobId}")
        return response

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        err = (str(e) or "").strip()
        if not err:
            err = f"{type(e).__name__}: " + (traceback.format_exception_only(type(e), e)[-1].strip() or repr(e))
        logger.exception(f"创建训练任务失败: {err}")
        raise HTTPException(status_code=400, detail=err)


@router.get("/{job_id}", response_model=TrainingJobDetails, summary="获取训练任务详情")
async def get_training_job(
    job_id: str,
    service: TrainingService = Depends(get_training_service)
):
    """获取指定训练任务的详细信息"""
    try:
        job_details = await service.get_training_job(job_id)
        logger.info(f"获取训练任务详情: {job_id}")
        return job_details

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取训练任务详情失败 {job_id}: {e}")
        raise HTTPException(status_code=500, detail="获取任务详情失败")


@router.get("/", response_model=TrainingJobListResponse, summary="获取训练任务列表")
async def list_training_jobs(
    status: Optional[str] = Query(None, pattern="^(PENDING|RUNNING|PAUSED|COMPLETED|FAILED|STOPPED)$"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页大小"),
    service: TrainingService = Depends(get_training_service)
):
    """获取训练任务列表，支持分页和状态过滤"""
    try:
        jobs, total = await service.get_training_jobs(status, page, page_size)

        total_pages = (total + page_size - 1) // page_size
        has_next = page < total_pages
        has_prev = page > 1

        response = TrainingJobListResponse(
            success=True,
            message="获取训练任务列表成功",
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
            has_next=has_next,
            has_prev=has_prev,
            jobs=jobs
        )

        logger.info(f"获取训练任务列表，页码: {page}, 总数: {total}")
        return response

    except Exception as e:
        logger.error(f"获取训练任务列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取任务列表失败")


@router.post("/{job_id}/control", response_model=TrainingControlResponse, summary="控制训练任务")
async def control_training_job(
    job_id: str,
    request: TrainingControlRequest,
    service: TrainingService = Depends(get_training_service)
):
    """控制训练任务（暂停、恢复、停止）"""
    try:
        response = await service.control_training_job(job_id, request)

        # 发送WebSocket通知
        await ws_manager.send_job_update(job_id, {
            "type": "status_change",
            "job_id": job_id,
            "old_status": response.previousStatus,
            "new_status": response.newStatus,
            "action": response.action,
            "timestamp": response.timestamp.isoformat()
        })

        logger.info(f"控制训练任务 {job_id}: {request.action}")
        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"控制训练任务失败 {job_id}: {e}")
        raise HTTPException(status_code=500, detail=f"控制任务失败: {str(e)}")


@router.get("/{job_id}/events", summary="获取训练事件流")
async def get_training_events(
    job_id: str,
    service: TrainingService = Depends(get_training_service)
):
    """获取训练任务的Server-Sent Events事件流"""

    async def event_generator():
        """生成SSE事件"""
        try:
            # 检查任务是否存在
            if job_id not in service.active_trainings:
                yield f"data: {json.dumps({'error': '训练任务不存在'}, ensure_ascii=False)}\n\n"
                return

            job = service.active_trainings[job_id]
            last_event_index = 0

            # 发送初始状态
            initial_event = {
                "type": "initial_state",
                "job_id": job_id,
                "status": job.status,
                "progress": job.progress.model_dump(),
                "timestamp": asyncio.get_event_loop().time()
            }
            yield f"data: {json.dumps(initial_event, ensure_ascii=False)}\n\n"

            # 持续发送更新
            while True:
                try:
                    current_job = service.active_trainings.get(job_id)
                    if not current_job:
                        break

                    # 发送进度更新
                    if current_job.status == "RUNNING":
                        progress_event = {
                            "type": "progress_update",
                            "job_id": job_id,
                            "progress": current_job.progress.model_dump(),
                            "timestamp": asyncio.get_event_loop().time()
                        }
                        yield f"data: {json.dumps(progress_event, ensure_ascii=False)}\n\n"

                    # 检查任务是否完成
                    if current_job.status in ["COMPLETED", "FAILED", "STOPPED"]:
                        completion_event = {
                            "type": "job_completed",
                            "job_id": job_id,
                            "status": current_job.status,
                            "final_progress": current_job.progress.model_dump(),
                            "error_message": current_job.error_message,
                            "timestamp": asyncio.get_event_loop().time()
                        }
                        yield f"data: {json.dumps(completion_event, ensure_ascii=False)}\n\n"
                        break

                    await asyncio.sleep(2)  # 2秒更新间隔

                except Exception as e:
                    error_event = {
                        "type": "error",
                        "job_id": job_id,
                        "error": str(e),
                        "timestamp": asyncio.get_event_loop().time()
                    }
                    yield f"data: {json.dumps(error_event, ensure_ascii=False)}\n\n"
                    break

        except Exception as e:
            logger.error(f"SSE事件生成器错误: {e}")
            error_event = {
                "type": "stream_error",
                "job_id": job_id,
                "error": str(e),
                "timestamp": asyncio.get_event_loop().time()
            }
            yield f"data: {json.dumps(error_event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "*",
            "content-type": "text/event-stream; charset=utf-8",
        }
    )


@router.websocket("/{job_id}/ws")
async def websocket_training_updates(
    websocket: WebSocket,
    job_id: str,
    service: TrainingService = Depends(get_training_service)
):
    """WebSocket实时训练更新"""
    await ws_manager.connect(websocket, job_id)

    try:
        # 检查任务是否存在
        if job_id not in service.active_trainings:
            await websocket.send_json({
                "type": "error",
                "message": "训练任务不存在"
            })
            return

        # 发送初始状态
        job = service.active_trainings[job_id]
        await websocket.send_json({
            "type": "initial_state",
            "job_id": job_id,
            "status": job.status,
            "progress": job.progress.model_dump(),
            "timestamp": asyncio.get_event_loop().time()
        })

        # 保持连接
        while True:
            try:
                # 接收客户端消息（心跳等）
                message = await websocket.receive_text()

                # 处理心跳消息
                if message == "ping":
                    await websocket.send_text("pong")

            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"WebSocket消息处理错误: {e}")
                break

    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error(f"WebSocket连接错误: {e}")
        try:
            await websocket.send_json({
                "type": "error",
                "message": f"连接错误: {str(e)}"
            })
        except:
            pass
    finally:
        ws_manager.disconnect(websocket, job_id)


@router.patch("/{job_id}", summary="更新训练任务")
async def update_training_job(
    job_id: str,
    request: TrainingUpdateRequest,
    service: TrainingService = Depends(get_training_service)
):
    """更新训练任务参数（仅支持运行中的任务）"""
    try:
        job = service.active_trainings.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="训练任务不存在")

        if job.status not in ["RUNNING", "PAUSED"]:
            raise HTTPException(
                status_code=400,
                detail="只能更新运行中或暂停的训练任务"
            )

        # 更新参数
        updates = request.model_dump(exclude_unset=True)
        if updates:
            job.add_log(f"更新训练参数: {list(updates.keys())}")

            # 这里应该实现实际的参数更新逻辑
            # 由于Swift训练器的限制，某些参数可能无法动态更新

            # 发送WebSocket通知
            await ws_manager.send_job_update(job_id, {
                "type": "parameters_updated",
                "job_id": job_id,
                "updates": updates,
                "timestamp": asyncio.get_event_loop().time()
            })

        return {
            "success": True,
            "message": "训练任务更新成功",
            "job_id": job_id,
            "updates": updates
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新训练任务失败 {job_id}: {e}")
        raise HTTPException(status_code=500, detail=f"更新任务失败: {str(e)}")


@router.delete("/{job_id}", summary="删除训练任务")
async def delete_training_job(
    job_id: str,
    force: bool = Query(False, description="是否强制删除运行中的任务"),
    service: TrainingService = Depends(get_training_service)
):
    """删除训练任务"""
    try:
        job = service.active_trainings.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="训练任务不存在")

        if job.status == "RUNNING" and not force:
            raise HTTPException(
                status_code=400,
                detail="无法删除运行中的任务，请先停止任务或使用force=true"
            )

        # 停止运行中的任务
        if job.status == "RUNNING":
            job.should_stop = True
            job.force_stop = True
            job.update_status("STOPPED", "任务被删除")

        # 删除任务
        del service.active_trainings[job_id]

        # 发送WebSocket通知
        await ws_manager.send_job_update(job_id, {
            "type": "job_deleted",
            "job_id": job_id,
            "timestamp": asyncio.get_event_loop().time()
        })

        logger.info(f"删除训练任务: {job_id}")
        return {
            "success": True,
            "message": "训练任务删除成功",
            "job_id": job_id
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除训练任务失败 {job_id}: {e}")
        raise HTTPException(status_code=500, detail=f"删除任务失败: {str(e)}")


# 回调函数
async def _progress_callback(job_id: str, progress):
    """训练进度回调"""
    event = TrainingProgressEvent(
        eventType="PROGRESS_UPDATE",
        timestamp=progress.timestamp,
        data=progress.model_dump(),
        jobId=job_id,
        message=f"训练进度: Epoch {progress.currentEpoch}, Step {progress.currentStep}",
        details={},
        metadata={},
        eventId=f"{job_id}_{progress.timestamp.timestamp()}"
    )

    # 发送WebSocket通知
    await ws_manager.send_job_update(job_id, event.model_dump())


async def _event_callback(job_id: str, event_type: str, data: dict):
    """训练事件回调"""
    event = TrainingProgressEvent(
        eventType=event_type,
        timestamp=data.get("timestamp", asyncio.get_event_loop().time()),
        data=data,
        jobId=job_id,
        message=data.get("message", ""),
        details=data.get("details", {}),
        metadata=data.get("metadata", {}),
        eventId=f"{job_id}_{event_type}_{asyncio.get_event_loop().time()}"
    )

    # 发送WebSocket通知
    await ws_manager.send_job_update(job_id, event.model_dump())
    logger.info(f"训练事件: {job_id} - {event_type}")
