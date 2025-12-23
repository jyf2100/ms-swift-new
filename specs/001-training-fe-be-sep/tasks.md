[
  {
    "id": "T001",
    "description": "创建项目基础结构",
    "story": "US1",
    "file_path": "backend/src/main.py",
    "commands": [
      "mkdir -p backend/src && mkdir -p backend/src/api && mkdir -p backend/src/services && mkdir -p backend/src/models && mkdir -p backend/tests"
    ]
  },
  {
    "id": "T002",
    "description": "设置FastAPI应用基础",
    "story": "US1",
    "file_path": "backend/src/main.py",
    "commands": [
      "创建FastAPI应用入口点"
    ]
  },
  {
    "id": "T003",
    "description": "实现训练服务基础",
    "story": "US1",
    "file_path": "backend/src/services/training_service.py",
    "commands": [
      "实现TrainingService类和基础API端点"
    ]
  },
  {
    "id": "T004",
    "description": "创建训练API路由",
    "story": "US1",
    "file_path": "backend/src/api/v1/training.py",
    "commands": [
      "实现训练相关的RESTful API端点"
    ]
  },
  {
    "id": "T005",
    "description": "实现模型配置API",
    "story": "US2",
    "file_path": "backend/src/api/v1/models.py",
    "commands": [
      "实现模型配置和管理的API端点"
    ]
  },
  {
    "id": "T006",
    "description": "实现监控API",
    "story": "US3",
    "file_path": "backend/src/api/v1/monitoring.py",
    "commands": [
      "实现WebSocket和Server-Sent Events实时监控API"
    ]
  }
]