# MS-SWIFT 后端 Dockerfile
FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
ENV DEBIAN_FRONTEND=noninteractive
ENV PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple
ENV PIP_EXTRA_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
ENV PIP_TIMEOUT=120
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    git \
    wget \
    vim \
    gnupg \
    lsb-release \
    && rm -rf /var/lib/apt/lists/*

# 安装 CUDA 支持（如果需要）
# 根据基础镜像可能需要调整 CUDA 安装方式
# 可选：CUDA 支持（基础镜像为 Debian slim，默认不安装）
# 如需 GPU 支持，请改用 NVIDIA 提供的 CUDA 基础镜像，并安装相应驱动

# 复制依赖文件
COPY requirements-base.txt .
# 先安装运行时基础依赖，避免拉取庞大的训练栈
RUN pip install --no-cache-dir --upgrade pip -i ${PIP_INDEX_URL} --extra-index-url ${PIP_EXTRA_INDEX_URL} && \
    pip install --no-cache-dir -r requirements-base.txt -i ${PIP_INDEX_URL} --extra-index-url ${PIP_EXTRA_INDEX_URL}

# 复制应用代码
COPY . .

# 可选：按需安装完整训练依赖（构建时通过 --build-arg INSTALL_TRAIN_DEPS=true 开启）
ARG INSTALL_TRAIN_DEPS=false
RUN if [ "$INSTALL_TRAIN_DEPS" = "true" ]; then \
      pip install --no-cache-dir -r requirements.txt -i ${PIP_INDEX_URL} --extra-index-url ${PIP_EXTRA_INDEX_URL}; \
    else \
      echo "跳过安装训练依赖，容器仅包含后端运行时"; \
    fi

# 创建非root用户
RUN useradd --create-home --shell /bin/bash swift && \
    chown -R swift:swift /app
USER swift

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# 启动命令
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
