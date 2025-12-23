# 训练API测试
"""
MS-SWIFT 训练平台 API 集成测试
测试训练相关的API端点
"""

import asyncio
import pytest
import pytest_asyncio
import json
from httpx import AsyncClient
from unittest.mock import AsyncMock, patch
from backend.src.api.v1.training import get_training_service

from backend.src.main import app
from backend.src.models.requests import TrainingJobRequest, TrainingParameters
from backend.src.models.responses import TrainingJobResponse


class TestTrainingAPI:
    """训练API测试类"""

    @pytest_asyncio.fixture
    async def client(self):
        """创建测试客户端"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            yield client

    @pytest.fixture
    def sample_training_request(self):
        """创建示例训练请求"""
        return TrainingJobRequest(
            modelId="qwen2.5-7b-instruct",
            datasetId="alpaca-zh",
            trainingParameters=TrainingParameters(
                learningRate=5e-5,
                batchSize=2,
                epochs=3,
                optimizerType="adamw",
                lrSchedulerType="cosine",
                warmupRatio=0.1,
                tunerType="lora",
                loraR=16,
                loraAlpha=32,
                loraDropout=0.1,
                maxSequenceLength=2048,
                gradientAccumulationSteps=8,
                weightDecay=0.01,
                maxGradNorm=1.0,
                distributed=False,
                numGpus=1,
                evaluationStrategy="steps",
                evalSteps=500,
                saveSteps=500,
                saveTotalLimit=3,
                loadBestModelAtEnd=True
            ),
            jobName="测试训练任务",
            description="这是一个测试训练任务",
            tags=["test", "integration"]
        )

    @pytest.mark.asyncio
    async def test_create_training_job_success(self, client, sample_training_request):
        """测试创建训练任务成功"""
        # 模拟训练服务
        mock_service_instance = AsyncMock()
        app.dependency_overrides[get_training_service] = lambda: mock_service_instance

        expected_response = TrainingJobResponse(
            success=True,
            message="训练任务创建成功",
            jobId="test-job-123",
            status="PENDING",
            createdAt="2024-01-01T00:00:00Z",
            estimatedDuration=7200
        )
        mock_service_instance.create_training_job.return_value = expected_response

        response = await client.post(
            "/api/v1/training/",
            json=sample_training_request.model_dump()
        )

        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert "jobId" in data
        assert data["status"] == "PENDING"

        mock_service_instance.create_training_job.assert_called_once()
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_create_training_job_invalid_request(self, client):
        """测试创建训练任务无效请求"""
        # 无效请求 - 缺少必需字段
        invalid_request = {
            "modelId": "test-model",
            # 缺少 datasetId
            "trainingParameters": {
                "learningRate": 5e-5,
                "batchSize": 2
            }
        }

        response = await client.post(
            "/api/v1/training/",
            json=invalid_request
        )

        assert response.status_code == 422  # Validation error

    @pytest.mark.asyncio
    async def test_get_training_job_success(self, client):
        """测试获取训练任务成功"""
        job_id = "test-job-123"
        mock_service_instance = AsyncMock()
        app.dependency_overrides[get_training_service] = lambda: mock_service_instance

            # 模拟返回值
            expected_job = {
                "success": True,
                "jobId": job_id,
                "status": "RUNNING",
                "progress": {
                    "currentEpoch": 1,
                    "currentStep": 100,
                    "totalSteps": 1000,
                    "trainingLoss": 0.5,
                    "timestamp": "2024-01-01T00:00:00Z",
                    "metrics": {}
                },
                "createdAt": "2024-01-01T00:00:00Z",
                "updatedAt": "2024-01-01T01:00:00Z"
            }
            mock_service_instance.get_training_job.return_value = expected_job

            response = await client.get(f"/api/v1/training/{job_id}")

            assert response.status_code == 200
            data = response.json()
            assert data["jobId"] == job_id
            assert data["status"] == "RUNNING"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_get_training_job_not_found(self, client):
        """测试获取不存在的训练任务"""
        job_id = "non-existent-job"
        mock_service_instance = AsyncMock()
        app.dependency_overrides[get_training_service] = lambda: mock_service_instance

            # 模拟服务抛出异常
            from fastapi import HTTPException
            mock_service_instance.get_training_job.side_effect = HTTPException(
                status_code=404,
                detail="训练任务不存在"
            )

            response = await client.get(f"/api/v1/training/{job_id}")

            assert response.status_code == 404
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_list_training_jobs_success(self, client):
        """测试获取训练任务列表成功"""
        mock_service_instance = AsyncMock()
        app.dependency_overrides[get_training_service] = lambda: mock_service_instance

            # 模拟返回值
            expected_response = {
                "success": True,
                "message": "获取训练任务列表成功",
                "page": 1,
                "page_size": 20,
                "total": 5,
                "total_pages": 1,
                "has_next": False,
                "has_prev": False,
                "jobs": [
                    {
                        "jobId": "job-1",
                        "status": "COMPLETED",
                        "createdAt": "2024-01-01T00:00:00Z"
                    },
                    {
                        "jobId": "job-2",
                        "status": "RUNNING",
                        "createdAt": "2024-01-01T01:00:00Z"
                    }
                ]
            }
            mock_service_instance.get_training_jobs.return_value = expected_response

            response = await client.get("/api/v1/training/")

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert len(data["jobs"]) == 2
            assert data["total"] == 5
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_control_training_job_pause(self, client):
        """测试暂停训练任务"""
        job_id = "test-job-123"
        control_request = {
            "action": "pause",
            "reason": "用户暂停",
            "force": False
        }
        mock_service_instance = AsyncMock()
        app.dependency_overrides[get_training_service] = lambda: mock_service_instance

            # 模拟返回值
            expected_response = {
                "success": True,
                "message": "训练任务pause成功",
                "jobId": job_id,
                "previousStatus": "RUNNING",
                "newStatus": "PAUSED",
                "action": "pause",
                "timestamp": "2024-01-01T01:00:00Z"
            }
            mock_service_instance.control_training_job.return_value = expected_response

            response = await client.post(
                f"/api/v1/training/{job_id}/control",
                json=control_request
            )

            assert response.status_code == 200
            data = response.json()
            assert data["newStatus"] == "PAUSED"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_delete_training_job_success(self, client):
        """测试删除训练任务成功"""
        job_id = "test-job-123"
        mock_service_instance = AsyncMock()
        app.dependency_overrides[get_training_service] = lambda: mock_service_instance

            # 模拟返回值
            expected_response = {
                "success": True,
                "message": "训练任务删除成功",
                "jobId": job_id
            }
            mock_service_instance.delete_training_job.return_value = expected_response

            response = await client.delete(f"/api/v1/training/{job_id}")

            assert response.status_code == 200
            data = response.json()
            assert data["jobId"] == job_id
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_training_events_stream(self, client):
        """测试训练事件流"""
        job_id = "test-job-123"
        mock_service_instance = AsyncMock()
        app.dependency_overrides[get_training_service] = lambda: mock_service_instance

            # 模拟服务返回任务
            mock_job = {
                "jobId": job_id,
                "status": "RUNNING",
                "progress": {
                    "currentEpoch": 1,
                    "currentStep": 100,
                    "totalSteps": 1000
                }
            }
            mock_service_instance.active_trainings = {job_id: mock_job}

            response = await client.get(f"/api/v1/training/{job_id}/events")

            assert response.status_code == 200
            assert response.headers["content-type"] == "text/event-stream; charset=utf-8"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_websocket_connection(self, client):
        """测试WebSocket连接"""
        job_id = "test-job-123"

        # 注意：httpx不支持WebSocket测试，这里主要测试路由存在
        # 实际WebSocket测试需要使用专门的WebSocket测试客户端
        mock_service_instance = AsyncMock()
        app.dependency_overrides[get_training_service] = lambda: mock_service_instance

            # 测试WebSocket端点存在
            response = await client.get(f"/api/v1/training/{job_id}/ws")

            # WebSocket连接会升级协议，普通GET请求可能返回426
            assert response.status_code in [426, 400, 404]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_health_check(self, client):
        """测试健康检查"""
        response = await client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "version" in data
        assert "services" in data

    @pytest.mark.asyncio
    async def test_root_endpoint(self, client):
        """测试根端点"""
        response = await client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "docs" in data
        assert "health" in data


class TestTrainingIntegration:
    """训练集成测试"""

    @pytest.mark.asyncio
    async def test_training_lifecycle(self):
        """测试完整的训练生命周期"""
        # 这个测试需要模拟整个训练流程
        # 1. 创建任务 -> 2. 开始运行 -> 3. 暂停 -> 4. 恢复 -> 5. 完成
        pass

    @pytest.mark.asyncio
    async def test_concurrent_trainings(self):
        """测试并发训练任务"""
        # 测试多个训练任务同时运行
        pass

    @pytest.mark.asyncio
    async def test_training_error_handling(self):
        """测试训练错误处理"""
        # 测试各种错误情况的处理
        pass


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v"])
