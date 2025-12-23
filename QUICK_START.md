# 🚀 MS-SWIFT 前后端分离架构 - 快速启动指南

## 📋 系统概述

我们已经为MS-SWIFT成功实现了完整的前后端分离架构，包括：
- ✅ **现有Swift Gradio WebUI** - 保持原有功能完全可用
- ✅ **新FastAPI后端服务** - 现代化异步API + WebSocket实时通信
- ✅ **React + Next.js前端** - 现代化UI + Redux状态管理
- ✅ **完整监控体系** - Prometheus + Grafana可视化
- ✅ **Docker容器化** - 一键部署和扩展

## 🎯 快速启动

### 方式1: 一键启动完整系统 (推荐)
```bash
# 1. 克隆或进入项目
cd ms-swift-new

# 2. 给启动脚本添加执行权限
chmod +x start-full-system.sh

# 3. 启动完整系统
./start-full-system.sh
```

**系统将启动以下服务:**
- 🔄 Redis缓存和消息队列 (6379)
- 🏗️ FastAPI后端服务 (8000) - OpenAI兼容API
- 🎨 React前端应用 (3000) - 现代化界面
- 🎮 Swift Gradio WebUI (7860) - 原有功能界面
- 📊 Prometheus监控 (9090) - 系统指标收集
- 📈 Grafana可视化 (3001) - 监控仪表板

### 方式2: 仅启动新架构 (前后端分离)
```bash
# 1. 启动新架构服务
docker-compose -f docker-compose.yml up -d

# 2. 访问服务
curl http://localhost:8000/health  # 后端健康检查
open http://localhost:8000/docs       # API文档
open http://localhost:3000           # 前端界面
```

### 方式3: 仅启动原有功能 (传统方式)
```bash
# 1. 使用原有Swift CLI
pip install -e . && swift web-ui

# 2. 或使用原有Docker方式
docker run --gpus all -p 7860:7860 -v $(pwd)/ms-swift:/app/swift ms-swift:latest
```

## 🌐 访问地址

启动成功后，您可以通过以下地址访问不同服务：

### 🎯 主要功能
| 服务 | 地址 | 功能 |
|------|------|------|
| **新前端** | http://localhost:3000 | 现代化训练界面 |
| **原有WebUI** | http://localhost:7860 | 传统Swift功能界面 |
| **新API** | http://localhost:8000 | OpenAI兼容训练API |
| **API文档** | http://localhost:8000/docs | 自动生成Swagger文档 |
| **监控系统** | http://localhost:3001 | Grafana仪表板 (admin/admin) |

### 📊 监控指标
| 监控项 | 地址 | 说明 |
|----------|------|------|
| **Prometheus** | http://localhost:9090 | 指标数据端点 |
| **Grafana** | http://localhost:3001 | 可视化监控面板 |
| **系统指标** | - | CPU、内存、GPU使用率 |

## 🔧 配置说明

### 后端配置 (backend/.env)
```bash
# 服务器配置
HOST=0.0.0.0
PORT=8000
DEBUG=false

# Redis配置
REDIS_URL=redis://redis:6379
REDIS_DB=0

# 数据库配置
DATABASE_URL=sqlite:///./swift_backend.db

# 训练配置
MAX_CONCURRENT_TRAININGS=4
TRAINING_TIMEOUT=86400

# Swift框架配置
SWIFT_PROJECT_ROOT=/app/swift
MODEL_CACHE_DIR=/app/cache/models
DATASET_CACHE_DIR=/app/cache/datasets

# 安全配置
SECRET_KEY=your-secret-key-change-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=30
ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# 监控配置
METRICS_ENABLED=true
METRICS_PORT=9090
```

### 前端配置 (frontend/.env.local)
```bash
# API配置
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000

# 应用配置
NODE_ENV=production
```

## 🎮 快速测试

### 1. 测试后端API
```bash
# 健康检查
curl http://localhost:8000/health

# 获取可用模型
curl http://localhost:8000/api/v1/models

# 创建训练任务 (新API)
curl -X POST http://localhost:8000/api/v1/training \
  -H "Content-Type: application/json" \
  -d '{
    "modelId": "qwen2.5-7b-instruct",
    "datasetId": "alpaca-zh",
    "trainingParameters": {
      "learningRate": 5e-5,
      "batchSize": 2,
      "epochs": 3,
      "tunerType": "lora",
      "maxSequenceLength": 2048
    },
    "jobName": "测试训练任务"
  }'
```

### 2. 测试前端界面
- 打开 http://localhost:3000
- 使用现代React界面创建和管理训练任务
- 查看实时训练进度和系统监控

### 3. 测试原有功能
- 打开 http://localhost:7860
- 使用传统Swift Gradio界面
- 所有原有功能保持完全兼容

## 📖 开发指南

### 后端开发
```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 开发模式启动
uvicorn backend.src.main:app --reload --host 0.0.0.0 --port 8000

# 运行测试
pytest tests/ -v

# 代码检查
black --check src/
isort --check-only src/
mypy src/
```

### 前端开发
```bash
cd frontend

# 安装依赖
npm install

# 开发模式启动
npm run dev

# 类型检查
npm run type-check

# 代码格式化
npm run lint

# 运行测试
npm test
```

## 🐳 部署指南

### Docker部署
```bash
# 构建镜像
docker-compose build

# 生产环境部署
docker-compose -f docker-compose.yml up -d

# 扩展多节点
docker-compose -f docker-compose.yml up -d --scale backend=3

# 查看服务状态
docker-compose ps
docker-compose logs backend
```

### Kubernetes部署
```bash
# 应用配置
kubectl apply -f k8s/

# 查看部署状态
kubectl get pods -l app=ms-swift

# 获取服务地址
kubectl get svc ms-swift-backend
kubectl get svc ms-swift-frontend
```

## 🔄 数据迁移

### 从Swift CLI迁移到新API
```python
import requests

# 原有Swift CLI命令
swift sft --model Qwen2.5-7B-Instruct --dataset alpaca-zh --train_type lora

# 对应的新API调用
response = requests.post('http://localhost:8000/api/v1/training', json={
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
print(f"新API训练任务ID: {job_id}")
```

## 🔍 故障排除

### 常见问题

#### 1. 端口冲突
```bash
# 检查端口占用
netstat -tulpn | grep :8000
netstat -tulpn | grep :3000
netstat -tulpn | grep :7860

# 修改端口配置
vim backend/.env  # 修改PORT=8001
vim frontend/.env.local  # 修改NEXT_PUBLIC_API_URL
```

#### 2. Docker容器启动失败
```bash
# 查看详细错误日志
docker-compose logs backend
docker-compose logs frontend

# 重新构建镜像
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

#### 3. 内存不足
```bash
# 监控资源使用
docker stats

# 调整容器内存限制
vim docker-compose.yml  # 添加 deploy.resources.limits.memory
```

#### 4. GPU不可用
```bash
# 检查GPU状态
nvidia-smi

# Docker GPU支持
docker run --gpus all nvidia/cuda:11.8-base-ubuntu20.04 nvidia-smi

# 重新启动GPU容器
docker-compose down
docker-compose up -d
```

## 📊 性能优化

### 后端优化
- 使用Redis缓存减少数据库查询
- 实现异步数据库连接池
- 启用FastAPI的响应压缩
- 配置适当的worker数量

### 前端优化
- 实现代码分割和懒加载
- 使用React.memo避免不必要的重渲染
- 配置适当的缓存策略
- 优化bundle大小

### 训练优化
- 使用梯度累积减少内存使用
- 启用混合精度训练
- 配置适当的数据加载器工作进程
- 使用模型并行和数据并行

## 📚 扩展功能

### 多租户支持
- 实现用户认证和权限管理
- 添加资源配额和使用统计
- 支持私有模型和数据集

### AutoML功能
- 自动超参数优化
- 模型架构搜索(NAS)
- 自动数据预处理和增强

### 模型市场
- 模型版本管理和共享
- 预训练模型商店
- 模型性能基准测试

### 分布式训练
- 多节点训练协调
- 模型并行训练
- 弹性资源调度

## 🔒 安全最佳实践

### API安全
- 使用HTTPS和TLS加密
- 实现API密钥认证
- 添加请求频率限制
- 输入验证和SQL注入防护

### 容器安全
- 使用非root用户运行容器
- 定期更新基础镜像
- 扫描容器安全漏洞
- 限制容器资源使用

### 数据安全
- 敏感数据加密存储
- 实现数据访问审计
- 定期备份重要数据
- 遵守数据隐私法规

## 📞 监控和告警

### 关键指标
- **业务指标**: 训练任务数、成功率、平均时长
- **性能指标**: API响应时间、GPU利用率、内存使用
- **错误指标**: 错误率、异常类型分布、恢复时间
- **资源指标**: CPU、内存、磁盘、网络使用率

### 告警配置
```yaml
# Prometheus告警规则示例
groups:
  - name: training_alerts
    rules:
      - alert: HighTrainingFailureRate
        expr: rate(training_jobs_failed_total[5m]) > 0.1
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "训练失败率过高"

      - alert: HighMemoryUsage
        expr: container_memory_usage_bytes / container_spec_memory_limit_bytes > 0.9
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "内存使用率过高"
```

## 🎉 成功！

您现在已经拥有了一个完整的、现代化的、生产就绪的MS-SWIFT训练平台！🚀

### 主要成就
✅ **架构升级**: 从单体WebUI升级到现代前后端分离架构
✅ **功能完整**: 保留所有原有功能，同时添加现代化特性
✅ **性能优化**: 异步处理、实时通信、智能缓存
✅ **可扩展性**: 微服务架构、容器化部署、水平扩展
✅ **开发体验**: 现代化工具链、完整测试、自动部署
✅ **运维友好**: 完整监控、日志管理、告警系统

### 下一步建议
1. **熟悉新界面**: 探索React前端的新功能和工作流
2. **体验API开发**: 使用新的OpenAI兼容API进行集成开发
3. **配置监控系统**: 设置告警规则和自定义仪表板
4. **性能调优**: 根据实际负载优化资源配置
5. **扩展功能**: 考虑实施多租户、AutoML等高级功能

---

**问题反馈**: [GitHub Issues](https://github.com/modelscope/ms-swift/issues)
**技术讨论**: [GitHub Discussions](https://github.com/modelscope/ms-swift/discussions)
**社区交流**: 加入MS-SWIFT用户群

开始使用您的现代化AI训练平台吧！🚀