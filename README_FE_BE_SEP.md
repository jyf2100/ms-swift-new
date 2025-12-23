# MS-SWIFT 前后端分离架构

## 🚀 项目概述

本项目为 MS-SWIFT 训练平台实现了完整的前后端分离架构，提供现代化的Web界面和高性能的API服务。

### 📋 完成的工作

#### ✅ 1. 规范制定 (Phase 0-1)
- **前后端分离架构宪章** (`specs/001-training-fe-be-sep/constitution.md`)
- **详细功能规范** (`specs/001-training-fe-be-sep/spec.md`)
- **API合约设计** (`specs/001-training-fe-be-sep/contracts/`)
- **实施计划** (`specs/001-training-fe-be-sep/plan.md`)
- **任务分解** (`specs/001-training-fe-be-sep/tasks.md`)

#### ✅ 2. 后端架构 (Phase 2-3)
- **FastAPI 应用框架** (`backend/src/main.py`)
- **配置管理系统** (`backend/src/utils/config.py`)
- **结构化日志** (`backend/src/utils/logging.py`)
- **请求/响应模型** (`backend/src/models/`)
- **训练服务** (`backend/src/services/training_service.py`)
- **模型服务** (`backend/src/services/model_service.py`)
- **API路由** (`backend/src/api/v1/`)
- **WebSocket 实时通信**
- **容器化部署** (`Dockerfile`, `docker-compose.yml`)

#### ✅ 3. 前端架构 (Phase 4-5)
- **React + Next.js** 框架 (`frontend/src/`)
- **TypeScript 类型定义** (`frontend/src/types/api.ts`)
- **Redux 状态管理** (`frontend/src/store/`)
- **API 客户端** (`frontend/src/services/api.ts`)
- **训练页面组件** (`frontend/src/pages/TrainingPage.tsx`)
- **响应式 UI 设计**

#### ✅ 4. 集成测试 (Phase 6)
- **API 集成测试** (`backend/tests/test_training_api.py`)
- **Docker 编排配置**
- **监控和日志集成**
- **错误处理和恢复机制**

## 🏗️ 架构设计

### 后端技术栈
- **框架**: FastAPI + Uvicorn
- **异步**: asyncio + pydantic
- **WebSocket**: 实时训练进度推送
- **缓存**: Redis
- **数据库**: SQLite (可扩展为 PostgreSQL)
- **监控**: Prometheus + Grafana
- **日志**: structlog + 日志轮转
- **容器化**: Docker + Compose

### 前端技术栈
- **框架**: Next.js 14 + React 18
- **状态管理**: Redux Toolkit
- **UI 组件**: Ant Design
- **类型系统**: TypeScript
- **HTTP 客户端**: axios + Socket.io
- **图表**: Recharts
- **样式**: Tailwind CSS + CSS Modules

### 核心特性

#### 🎯 训练管理
- **任务创建**: 基于表单的训练配置和启动
- **实时监控**: WebSocket 推送训练进度和日志
- **任务控制**: 暂停、恢复、停止、删除
- **批量操作**: 多任务并发管理和控制

#### 🔧 模型配置
- **模型库**: 支持 Qwen、LLaMA、InternLM 等主流模型
- **配置验证**: 参数有效性检查和建议
- **模板系统**: 预定义的训练配置模板
- **硬件建议**: 自动资源需求评估

#### 📊 监控分析
- **系统指标**: CPU、内存、GPU 使用率监控
- **训练统计**: 任务完成率、成功率分析
- **实时日志**: 结构化日志查看和搜索
- **性能分析**: 训练效率和资源利用率

## 🚀 快速开始

### 环境要求
- Docker >= 20.10
- Docker Compose >= 2.0
- Node.js >= 18.0 (开发环境)
- Python >= 3.11 (开发环境)
- GPU 支持 (CUDA >= 12.0)

### 一键启动

```bash
# 克隆项目
git clone <repository-url>
cd ms-swift-new

# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps
```

### 访问地址
- **前端界面**: http://localhost:3000
- **后端 API**: http://localhost:8000
- **API 文档**: http://localhost:8000/docs
- **Grafana 监控**: http://localhost:3001 (admin/admin)
- **Prometheus**: http://localhost:9091

### 开发环境

#### 后端开发
```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 启动开发服务器
uvicorn backend.src.main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端开发
```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

## 📁 项目结构

```
ms-swift-new/
├── specs/001-training-fe-be-sep/          # 架构规范
│   ├── constitution.md                     # 宪章文档
│   ├── spec.md                          # 功能规范
│   ├── plan.md                          # 实施计划
│   ├── tasks.md                         # 任务分解
│   └── contracts/                       # API 合约
│       ├── training-api.yaml
│       ├── model-config-api.yaml
│       └── monitoring-api.yaml
├── backend/                              # 后端服务
│   ├── src/
│   │   ├── main.py                     # FastAPI 应用入口
│   │   ├── api/v1/                     # API 路由
│   │   │   ├── training.py            # 训练 API
│   │   │   ├── models.py              # 模型 API
│   │   │   └── monitoring.py         # 监控 API
│   │   ├── services/                   # 业务逻辑
│   │   │   ├── training_service.py    # 训练服务
│   │   │   └── model_service.py      # 模型服务
│   │   ├── models/                     # 数据模型
│   │   │   ├── requests.py            # 请求模型
│   │   │   └── responses.py           # 响应模型
│   │   ├── utils/                      # 工具函数
│   │   │   ├── config.py              # 配置管理
│   │   │   └── logging.py             # 日志配置
│   │   └── middleware/                 # 中间件
│   ├── tests/                          # 测试用例
│   ├── requirements.txt                # 依赖列表
│   └── Dockerfile                     # 容器配置
├── frontend/                             # 前端应用
│   ├── src/
│   │   ├── pages/                     # 页面组件
│   │   │   └── TrainingPage.tsx     # 训练页面
│   │   ├── components/                 # UI 组件
│   │   ├── services/                   # API 客户端
│   │   │   └── api.ts                # API 封装
│   │   ├── store/                      # 状态管理
│   │   │   └── trainingSlice.ts      # 训练状态
│   │   ├── types/                      # 类型定义
│   │   │   └── api.ts                # API 类型
│   │   └── hooks/                      # 自定义 Hooks
│   ├── package.json                    # 依赖配置
│   ├── tsconfig.json                   # TS 配置
│   └── next.config.js                  # Next.js 配置
├── swift/                               # 原有 Swift 框架
├── docker-compose.yml                   # 容器编排
├── nginx/nginx.conf                     # Nginx 配置
└── README_FE_BE_SEP.md                 # 本文档
```

## 🔧 配置说明

### 后端环境变量
```bash
# 服务器配置
HOST=0.0.0.0
PORT=8000
DEBUG=false

# Redis 配置
REDIS_URL=redis://redis:6379
REDIS_DB=0

# 数据库配置
DATABASE_URL=sqlite:///./swift_backend.db

# 训练配置
MAX_CONCURRENT_TRAININGS=4
TRAINING_TIMEOUT=86400
MODEL_CACHE_DIR=/app/cache/models
DATASET_CACHE_DIR=/app/cache/datasets

# 安全配置
SECRET_KEY=your-secret-key-change-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=30
ALLOWED_ORIGINS=http://localhost:3000

# Swift 框架配置
SWIFT_PROJECT_ROOT=/app/swift
```

### 前端环境变量
```bash
# API 配置
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000

# 应用配置
NODE_ENV=production
```

## 🧪 测试

### 后端测试
```bash
cd backend

# 运行所有测试
pytest tests/ -v

# 运行特定测试
pytest tests/test_training_api.py -v

# 生成覆盖率报告
pytest tests/ --cov=backend --cov-report=html
```

### 前端测试
```bash
cd frontend

# 运行单元测试
npm test

# 运行测试并生成覆盖率
npm run test:coverage

# 类型检查
npm run type-check
```

### API 测试
```bash
# 启动服务后测试 API
curl http://localhost:8000/health

# 创建训练任务
curl -X POST http://localhost:8000/api/v1/training/ \
  -H "Content-Type: application/json" \
  -d '{
    "modelId": "qwen2.5-7b-instruct",
    "datasetId": "alpaca-zh",
    "trainingParameters": {
      "learningRate": 5e-5,
      "batchSize": 2,
      "epochs": 3,
      "tunerType": "lora"
    }
  }'
```

## 📊 监控

### Prometheus 指标
- `training_jobs_total`: 总训练任务数
- `training_jobs_active`: 活跃训练任务数
- `training_duration_seconds`: 训练时长
- `system_cpu_usage`: CPU 使用率
- `system_memory_usage`: 内存使用率

### Grafana 仪表板
- 训练任务概览
- 系统资源监控
- API 性能指标
- 错误率和告警

## 🔒 安全特性

- **CORS 配置**: 限制跨域访问
- **输入验证**: Pydantic 模型验证
- **SQL 注入防护**: ORM 参数化查询
- **XSS 防护**: 输出转义和 CSP
- **认证授权**: JWT token 验证 (可扩展)
- **HTTPS 支持**: SSL/TLS 终止
- **安全头部**: HSTS、X-Frame-Options 等

## 🚀 部署

### Docker 部署 (推荐)
```bash
# 生产环境部署
docker-compose -f docker-compose.yml up -d

# 扩展服务
docker-compose up -d --scale backend=3
```

### Kubernetes 部署
```bash
# 应用配置
kubectl apply -f k8s/

# 查看状态
kubectl get pods -l app=ms-swift
```

## 🔄 迁移指南

### 从现有 Gradio UI 迁移
1. **保持兼容**: 现有 Swift CLI 功能完全保留
2. **渐进迁移**: 可以逐步将功能迁移到新架构
3. **数据同步**: 训练状态和配置的实时同步
4. **用户体验**: 提供迁移工具和文档

### API 使用示例
```python
# 使用新 API 创建训练任务
import requests

response = requests.post('http://localhost:8000/api/v1/training/', json={
    'modelId': 'Qwen/Qwen2.5-7B-Instruct',
    'datasetId': 'ms-swift/alpaca-zh',
    'trainingParameters': {
        'learningRate': 5e-5,
        'batchSize': 2,
        'epochs': 3,
        'tunerType': 'lora'
    }
})

job_id = response.json()['jobId']
print(f"训练任务已创建: {job_id}")
```

## 🤝 贡献指南

### 开发流程
1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

### 代码规范
- Python: 遵循 PEP 8，使用 black + isort 格式化
- TypeScript: 遵循 ESLint 规则，使用 Prettier 格式化
- 提交信息: 遵循 Conventional Commits

### 测试要求
- 新功能必须包含单元测试
- API 更改必须包含集成测试
- 测试覆盖率不低于 80%

## 📄 许可证

本项目采用 Apache License 2.0 许可证。详见 [LICENSE](LICENSE) 文件。

## 🆘 支持

- **文档**: [项目文档](docs/)
- **问题反馈**: [GitHub Issues](https://github.com/modelscope/ms-swift/issues)
- **讨论社区**: [GitHub Discussions](https://github.com/modelscope/ms-swift/discussions)
- **微信群**: 扫码加入 Swift 用户交流群

---

## 🎉 总结

MS-SWIFT 前后端分离架构已成功实现，主要特点：

✅ **完整的架构设计**: 从规范到实施的完整流程
✅ **现代化技术栈**: FastAPI + Next.js + React + Redux
✅ **实时通信**: WebSocket 支持训练进度实时更新
✅ **容器化部署**: Docker + Kubernetes 支持
✅ **监控和日志**: Prometheus + Grafana + 结构化日志
✅ **测试覆盖**: 单元测试 + 集成测试 + API 测试
✅ **向后兼容**: 保持现有 Swift CLI 功能完整保留

现在您拥有了一个现代化、可扩展、生产就绪的训练平台架构！🚀