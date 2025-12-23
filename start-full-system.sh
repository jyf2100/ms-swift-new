#!/bin/bash

# MS-SWIFT 完整系统启动脚本
# 启动现有Swift功能 + 新前后端分离架构

set -e

echo "🚀 启动MS-SWIFT完整系统..."
echo "包含: Swift WebUI + FastAPI后端 + React前端 + 监控系统"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 检查Docker和Docker Compose
check_dependencies() {
    echo -e "${BLUE}检查依赖...${NC}"

    if ! command -v docker &> /dev/null; then
        echo -e "${RED}错误: Docker未安装${NC}"
        exit 1
    fi

    if ! command -v docker-compose &> /dev/null; then
        echo -e "${RED}错误: Docker Compose未安装${NC}"
        exit 1
    fi

    # 检查docker-compose.yml文件
    if [[ ! -f "docker-compose-full.yml" ]]; then
        echo -e "${RED}错误: docker-compose-full.yml文件不存在${NC}"
        exit 1
    fi

    echo -e "${GREEN}✓ 依赖检查通过${NC}"
}

# 创建必要的目录
setup_directories() {
    echo -e "${BLUE}创建必要的目录...${NC}"

    mkdir -p logs
    mkdir -p data/{redis,postgres,prometheus,grafana}
    mkdir -p cache/{models,datasets}

    echo -e "${GREEN}✓ 目录创建完成${NC}"
}

# 构建和启动服务
start_services() {
    echo -e "${BLUE}构建和启动MS-SWIFT服务...${NC}"

    # 使用docker-compose-full.yml
    export COMPOSE_FILE="docker-compose-full.yml"

    # 构建镜像
    echo -e "${YELLOW}🔨 构建服务镜像...${NC}"
    docker-compose -f $COMPOSE_FILE build --parallel

    # 启动服务
    echo -e "${YELLOW}🚀 启动所有服务...${NC}"
    docker-compose -f $COMPOSE_FILE up -d

    echo -e "${GREEN}✅ MS-SWIFT系统启动完成！${NC}"
}

# 等待服务启动
wait_for_services() {
    echo -e "${BLUE}等待服务启动...${NC}"

    # 等待Redis
    echo -n "等待Redis..."
    until docker-compose -f $COMPOSE_FILE exec -T redis redis-cli ping &> /dev/null; do
        echo -n "."
        sleep 1
    done
    echo -e " ${GREEN}✓${NC}"

    # 等待后端API
    echo -n "等待后端API..."
    until curl -s http://localhost:8000/health &> /dev/null; do
        echo -n "."
        sleep 2
    done
    echo -e " ${GREEN}✓${NC}"

    # 等待前端
    echo -n "等待前端应用..."
    until curl -s http://localhost:3000 &> /dev/null; do
        echo -n "."
        sleep 2
    done
    echo -e " ${GREEN}✓${NC}"

    # 等待Swift WebUI
    echo -n "等待Swift WebUI..."
    until curl -s http://localhost:7860 &> /dev/null; do
        echo -n "."
        sleep 3
    done
    echo -e " ${GREEN}✓${NC}"

    # 等待Prometheus
    echo -n "等待Prometheus..."
    until curl -s http://localhost:9090/-/ready &> /dev/null; do
        echo -n "."
        sleep 2
    done
    echo -e " ${GREEN}✓${NC}"

    # 等待Grafana
    echo -n "等待Grafana..."
    until curl -s http://localhost:3001/api/health &> /dev/null; do
        echo -n "."
        sleep 3
    done
    echo -e " ${GREEN}✓${NC}"

    echo -e "\n${GREEN}所有服务启动完成！${NC}"
}

# 显示服务状态
show_service_status() {
    echo -e "${BLUE}检查服务状态...${NC}"

    # 检查Docker容器状态
    echo -e "${YELLOW}Docker容器状态:${NC}"
    docker-compose -f $COMPOSE_FILE ps

    # 检查端口占用
    echo -e "\n${YELLOW}端口占用情况:${NC}"
    for port in 7860 8000 3000 6379 5432 9090 3001; do
        if lsof -Pi :$port &> /dev/null; then
            echo -e "  ${GREEN}✓${NC} 端口 $port (${$(lsof -Pi :$port | head -1 | awk '{print $1}')})"
        else
            echo -e "  ${RED}✗${NC} 端口 $port 未占用"
        fi
    done
}

# 显示访问信息
show_access_info() {
    echo -e "\n${GREEN}🎉 MS-SWIFT系统启动成功！${NC}"
    echo -e "\n${BLUE}=== 服务访问地址 ===${NC}"
    echo -e "${YELLOW}🖥️  现有Swift WebUI (Gradio):${NC}     ${BLUE}http://localhost:7860${NC}"
    echo -e "${YELLOW}🔧  新FastAPI后端服务:${NC}           ${BLUE}http://localhost:8000${NC}"
    echo -e "${YELLOW}🖥️  新React前端应用:${NC}           ${BLUE}http://localhost:3000${NC}"
    echo -e "${YELLOW}📊  API文档 (Swagger):${NC}           ${BLUE}http://localhost:8000/docs${NC}"
    echo -e "${YELLOW}📈  Prometheus监控:${NC}           ${BLUE}http://localhost:9090${NC}"
    echo -e "${YELLOW}📊  Grafana可视化:${NC}            ${BLUE}http://localhost:3001${NC} (admin/admin)"
    echo -e "\n${BLUE}=== 健康检查端点 ===${NC}"
    echo -e "${YELLOW}后端API:${NC}                       ${BLUE}curl http://localhost:8000/health${NC}"
    echo -e "${YELLOW}前端应用:${NC}                       ${BLUE}curl http://localhost:3000${NC}"
    echo -e "\n${BLUE}=== 快速测试命令 ===${NC}"
    echo -e "${YELLOW}创建训练任务 (新API):${NC}"
    echo -e "${BLUE}curl -X POST http://localhost:8000/api/v1/training/ \\"
    echo -e "${BLUE}  -H 'Content-Type: application/json' \\"
    echo -e "${BLUE}  -d '{\"modelId\":\"qwen2.5-7b-instruct\",\"datasetId\":\"alpaca-zh\",\"trainingParameters\":{\"learningRate\":5e-5,\"batchSize\":2,\"epochs\":3}}'"
    echo -e "\n${YELLOW}启动Swift CLI训练 (传统方式):${NC}"
    echo -e "${BLUE}docker-compose -f $COMPOSE_FILE exec swift-webui swift sft --model Qwen/Qwen2.5-7B-Instruct --dataset ms-swift/alpaca-zh --train_type lora"
    echo -e "\n${BLUE}=== 日志查看 ===${NC}"
    echo -e "${YELLOW}查看所有服务日志:${NC}           ${BLUE}docker-compose -f $COMPOSE_FILE logs -f${NC}"
    echo -e "${YELLOW}查看特定服务日志:${NC}           ${BLUE}docker-compose -f $COMPOSE_FILE logs -f [service-name]${NC}"
    echo -e "\n${BLUE}=== 停止系统 ===${NC}"
    echo -e "${YELLOW}停止所有服务:${NC}               ${BLUE}docker-compose -f $COMPOSE_FILE down${NC}"
    echo -e "${YELLOW}清理数据卷:${NC}                 ${BLUE}docker-compose -f $COMPOSE_FILE down -v${NC}"
}

# 主函数
main() {
    echo -e "${GREEN}🚀 MS-SWIFT 完整系统启动脚本${NC}"
    echo -e "${BLUE}集成现有Swift功能 + 新前后端分离架构${NC}"

    check_dependencies
    setup_directories

    # 询问用户启动选项
    echo -e "\n${YELLOW}请选择启动选项:${NC}"
    echo -e "${BLUE}1)${NC} 启动完整系统 (推荐)"
    echo -e "${BLUE}2)${NC} 仅启动新架构 (FastAPI + React)"
    echo -e "${BLUE}3)${NC} 仅启动现有WebUI (传统方式)"
    echo -e "${BLUE}4)${NC} 启动开发环境 (挂载源码)"
    read -p "请输入选项 [1-4]: " choice

    case $choice in
        1)
            echo -e "${GREEN}启动完整系统...${NC}"
            export COMPOSE_FILE="docker-compose-full.yml"
            ;;
        2)
            echo -e "${GREEN}启动新架构...${NC}"
            export COMPOSE_FILE="docker-compose-new-arch.yml"
            # 创建新架构的compose文件
            cat > docker-compose-new-arch.yml << 'EOF'
version: '3.8'

services:
  redis:
    image: redis:7.2-alpine
    container_name: swift-redis
    restart: unless-stopped
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: swift-backend
    restart: unless-stopped
    ports:
      - "8000:8000"
      - "9090:9090"
    environment:
      - REDIS_URL=redis://redis:6379
      - REDIS_DB=0
      - DATABASE_URL=sqlite:///./swift_backend.db
      - HOST=0.0.0.0
      - PORT=8000
      - DEBUG=false
      - LOG_LEVEL=INFO
      - SWIFT_PROJECT_ROOT=/app/swift
      - MAX_CONCURRENT_TRAININGS=4
      - TRAINING_TIMEOUT=86400
      - MODEL_CACHE_DIR=/app/cache/models
      - DATASET_CACHE_DIR=/app/cache/datasets
      - METRICS_ENABLED=true
      - METRICS_PORT=9090
      - SECRET_KEY=swift-production-secret-key
      - ACCESS_TOKEN_EXPIRE_MINUTES=30
      - ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
    volumes:
      - ./backend:/app
      - ./swift:/app/swift
      - swift_cache:/app/cache/models
      - dataset_cache:/app/cache/datasets
      - backend_data:/app/data
      - swift_logs:/app/logs
    depends_on:
      - redis
    networks:
      - swift-network
    command: ["uvicorn", "backend.src.main:app", "--host", "0.0.0.0", "--port", "8000"]

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: swift-frontend
    restart: unless-stopped
    ports:
      - "3000:3000"
    environment:
      - NODE_ENV=production
      - NEXT_PUBLIC_API_URL=http://localhost:8000
      - NEXT_PUBLIC_WS_URL=ws://localhost:8000
      - NEXT_PUBLIC_SWIFT_UI_URL=http://localhost:7860
    volumes:
      - ./frontend:/app
      - frontend_build:/app/.next
    depends_on:
      - backend
    networks:
      - swift-network

volumes:
  redis_data:
    driver: local
  swift_cache:
    driver: local
  dataset_cache:
    driver: local
  backend_data:
    driver: local
  swift_logs:
    driver: local
  frontend_build:
    driver: local

networks:
  swift-network:
    driver: bridge
    ipam:
      config:
        - subnet: 172.20.0.0/16
          gateway: 172.20.0.1
EOF
            ;;
        3)
            echo -e "${GREEN}启动现有WebUI...${NC}"
            export COMPOSE_FILE="docker-compose-traditional.yml"
            # 创建传统方式的compose文件
            cat > docker-compose-traditional.yml << 'EOF'
version: '3.8'

services:
  swift-webui:
    build:
      context: .
      dockerfile: Dockerfile.swift
    container_name: swift-webui
    restart: unless-stopped
    ports:
      - "7860:7860"
    environment:
      - PYTHONPATH=/app
      - PYTHONUNBUFFERED=1
      - CUDA_VISIBLE_DEVICES=0
    volumes:
      - ./swift:/app/swift
      - ./examples:/app/examples
      - swift_cache:/app/cache/models
      - swift_logs:/app/logs
    networks:
      - swift-network
    command: >
      bash -c "
        export PYTHONPATH=/app:$PYTHONPATH
        export SWIFT_UI_LANG=zh
        swift web-ui --host 0.0.0.0 --port 7860
      "

  redis:
    image: redis:7.2-alpine
    container_name: swift-redis
    restart: unless-stopped
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes
    networks:
      - swift-network

volumes:
  redis_data:
    driver: local
  swift_cache:
    driver: local
  swift_logs:
    driver: local

networks:
  swift-network:
    driver: bridge
    ipam:
      config:
        - subnet: 172.30.0.0/16
          gateway: 172.30.0.1
EOF
            ;;
        4)
            echo -e "${GREEN}启动开发环境...${NC}"
            export COMPOSE_FILE="docker-compose-dev.yml"
            # 创建开发环境的compose文件
            cat > docker-compose-dev.yml << 'EOF'
version: '3.8'

services:
  swift-webui:
    build:
      context: .
      dockerfile: Dockerfile.dev
    container_name: swift-webui-dev
    restart: unless-stopped
    ports:
      - "7860:7860"
    environment:
      - PYTHONPATH=/app:$PYTHONPATH
      - PYTHONUNBUFFERED=1
      - CUDA_VISIBLE_DEVICES=0
      - DEBUG=1
    volumes:
      - ./swift:/app/swift
      - ./examples:/app/examples
      - swift_cache:/app/cache/models
      - swift_logs:/app/logs
    networks:
      - swift-network
    command: >
      bash -c "
        export PYTHONPATH=/app:$PYTHONPATH
        export SWIFT_UI_LANG=zh
        python -m pip install -e .
        swift web-ui --host 0.0.0.0 --port 7860 --reload
      "
    stdin_open: true
    tty: true

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile.dev
    container_name: swift-backend-dev
    restart: unless-stopped
    ports:
      - "8000:8000"
    environment:
      - REDIS_URL=redis://redis:6379
      - REDIS_DB=0
      - DATABASE_URL=sqlite:///./swift_backend.db
      - HOST=0.0.0.0
      - PORT=8000
      - DEBUG=true
      - LOG_LEVEL=DEBUG
      - SWIFT_PROJECT_ROOT=/app/swift
      - RELOAD=true
    volumes:
      - ./backend:/app
      - ./swift:/app/swift
      - swift_cache:/app/cache/models
      - dataset_cache:/app/cache/datasets
      - backend_data:/app/data
      - swift_logs:/app/logs
    depends_on:
      - redis
    networks:
      - swift-network
    command: ["uvicorn", "backend.src.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.dev
    container_name: swift-frontend-dev
    restart: unless-stopped
    ports:
      - "3000:3000"
    environment:
      - NODE_ENV=development
      - NEXT_PUBLIC_API_URL=http://localhost:8000
      - NEXT_PUBLIC_WS_URL=ws://localhost:8000
      - CHOKIDAR_USEPOLLING=true
    volumes:
      - ./frontend:/app
      - ./frontend:/app/node_modules
      - frontend_build:/app/.next
    depends_on:
      - backend
    networks:
      - swift-network
    command: ["npm", "run", "dev"]

  redis:
    image: redis:7.2-alpine
    container_name: swift-redis-dev
    restart: unless-stopped
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes
    networks:
      - swift-network

volumes:
  redis_data:
    driver: local
  swift_cache:
    driver: local
  dataset_cache:
    driver: local
  backend_data:
    driver: local
  swift_logs:
    driver: local
  frontend_build:
    driver: local

networks:
  swift-network:
    driver: bridge
    ipam:
      config:
        - subnet: 172.40.0.0/16
          gateway: 172.40.0.1
EOF
            ;;
        *)
            echo -e "${RED}无效选项，使用默认完整系统启动${NC}"
            export COMPOSE_FILE="docker-compose-full.yml"
            ;;
    esac

    # 构建和启动服务
    start_services

    # 等待服务启动
    wait_for_services

    # 显示服务状态
    show_service_status

    # 显示访问信息
    show_access_info

    echo -e "\n${GREEN}🎉 系统启动完成！开始使用MS-SWIFT吧！${NC}"
}

# 捕获退出信号
trap 'echo -e "\n${YELLOW}正在停止服务...${NC}"; docker-compose -f $COMPOSE_FILE down; echo -e "${GREEN}✓ 服务已停止${NC}"' EXIT INT TERM

# 检查是否以root权限运行
if [[ $EUID -eq 0 ]]; then
    echo -e "${RED}警告: 建议不要以root权限运行此脚本${NC}"
fi

# 运行主函数
main "$@"