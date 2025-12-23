# Swift 使用示例指南

本文件为 Claude Code 在处理 Swift 示例代码时提供专门指导。

## 示例代码结构

### 目录组织
```
examples/
├── train/                    # 训练示例
│   ├── full/                # 全参数训练
│   ├── lora/                # LoRA微调
│   ├── rlhf/                # RLHF训练
│   ├── multimodal/          # 多模态训练
│   └── multigpu/            # 多GPU训练
├── infer/                    # 推理示例
│   ├── vllm/                # vLLM推理
│   ├── sglang/              # SGLang推理
│   ├── lmdeploy/            # LMDeploy推理
│   └── pytorch/             # PyTorch推理
├── deploy/                   # 部署示例
│   ├── api/                 # API服务部署
│   ├── web_ui/              # Web界面部署
│   └── docker/              # Docker部署
├── eval/                     # 评估示例
├── export/                   # 模型导出示例
└── yaml/                     # YAML配置示例
```

## 训练示例

### LoRA微调示例

**基础LoRA训练** (`examples/train/lora/train_lora.sh`)
```bash
#!/bin/bash

# 设置环境变量
export CUDA_VISIBLE_DEVICES=0,1
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# 模型配置
MODEL_NAME="Qwen/Qwen2.5-7B-Instruct"
DATASET="alpaca_zh"
OUTPUT_DIR="output/qwen2.5-7b-lora"

# 训练参数
python -m swift.cli.sft \
    --model ${MODEL_NAME} \
    --dataset ${DATASET} \
    --train_type lora \
    --lora_rank 16 \
    --lora_alpha 32 \
    --lora_dropout 0.1 \
    --learning_rate 5e-5 \
    --batch_size 2 \
    --gradient_accumulation_steps 8 \
    --num_train_epochs 3 \
    --max_length 2048 \
    --output_dir ${OUTPUT_DIR} \
    --logging_steps 10 \
    --save_steps 500 \
    --eval_steps 500 \
    --save_total_limit 3 \
    --load_best_model_at_end \
    --metric_for_best_model "eval_loss" \
    --greater_is_better false \
    --fp16 \
    --deepspeed_config "configs/deepspeed_zero2.json" \
    --gradient_checkpointing \
    --report_to "tensorboard" \
    --run_name "qwen2.5-lora-${DATASET}" \
    --do_train \
    --do_eval
```

**多GPU分布式训练** (`examples/train/multigpu/train_distributed.sh`)
```bash
#!/bin/bash

# 分布式训练配置
NNODES=1
NPROC_PER_NODE=4
MASTER_PORT=29500
MASTER_ADDR=localhost

# 环境变量
export CUDA_VISIBLE_DEVICES=0,1,2,3
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# 模型和数据
MODEL_NAME="Qwen/Qwen2.5-14B-Instruct"
DATASET="custom_dataset"
OUTPUT_DIR="output/qwen2.5-14b-lora"

# 启动分布式训练
torchrun \
    --nnodes=${NNODES} \
    --nproc_per_node=${NPROC_PER_NODE} \
    --master_port=${MASTER_PORT} \
    --master_addr=${MASTER_ADDR} \
    -m swift.cli.sft \
    --model ${MODEL_NAME} \
    --dataset ${DATASET} \
    --train_type lora \
    --lora_rank 32 \
    --lora_alpha 64 \
    --learning_rate 1e-5 \
    --per_device_train_batch_size 1 \
    --gradient_accumulation_steps 16 \
    --num_train_epochs 3 \
    --max_length 4096 \
    --output_dir ${OUTPUT_DIR} \
    --logging_steps 1 \
    --save_steps 200 \
    --save_total_limit 2 \
    --bf16 \
    --deepspeed_config "configs/deepspeed_zero3.json" \
    --gradient_checkpointing \
    --packing_samples true \
    --dataloader_num_workers 4 \
    --remove_unused_columns false \
    --ddp_find_unused_parameters false \
    --ddp_backend nccl \
    --do_train
```

### RLHF训练示例

**DPO训练** (`examples/train/rlhf/train_dpo.sh`)
```bash
#!/bin/bash

export CUDA_VISIBLE_DEVICES=0,1

# 基础模型和奖励模型
BASE_MODEL="Qwen/Qwen2.5-7B-Instruct"
REWARD_MODEL="output/reward_model"
DATASET="preference_dataset"
OUTPUT_DIR="output/qwen2.5-dpo"

# DPO训练
python -m swift.cli.rlhf \
    --rlhf_type dpo \
    --model ${BASE_MODEL} \
    --reward_model ${REWARD_MODEL} \
    --dataset ${DATASET} \
    --train_type lora \
    --lora_rank 16 \
    --lora_alpha 32 \
    --learning_rate 1e-6 \
    --beta 0.1 \
    --per_device_train_batch_size 2 \
    --gradient_accumulation_steps 8 \
    --num_train_epochs 2 \
    --max_length 2048 \
    --output_dir ${OUTPUT_DIR} \
    --logging_steps 10 \
    --save_steps 100 \
    --save_total_limit 3 \
    --fp16 \
    --gradient_checkpointing \
    --report_to "tensorboard" \
    --do_train
```

**GRPO训练** (`examples/train/rlhf/train_grpo.sh`)
```bash
#!/bin/bash

export CUDA_VISIBLE_DEVICES=0,1,2,3

# GRPO配置
MODEL_NAME="Qwen/Qwen2.5-7B-Instruct"
DATASET="grpo_dataset"
OUTPUT_DIR="output/qwen2.5-grpo"

# 使用vLLM生成器进行GRPO训练
python -m swift.cli.rlhf \
    --rlhf_type grpo \
    --model ${MODEL_NAME} \
    --dataset ${DATASET} \
    --train_type full \
    --learning_rate 1e-6 \
    --per_device_train_batch_size 1 \
    --gradient_accumulation_steps 32 \
    --num_train_epochs 1 \
    --max_length 1024 \
    --output_dir ${OUTPUT_DIR} \
    --infer_backend vllm \
    --vllm_config "{\"tensor_model_parallel_size\": 2}" \
    --generation_config "{\"max_new_tokens\": 512, \"temperature\": 0.7}" \
    --reward_model "models/reward_model" \
    --kl_coef 0.1 \
    --cliprange 0.2 \
    --value_loss_coef 0.1 \
    --logging_steps 1 \
    --save_steps 50 \
    --fp16 \
    --gradient_checkpointing \
    --do_train
```

### 多模态训练示例

**视觉语言模型训练** (`examples/train/multimodal/train_vision_language.sh`)
```bash
#!/bin/bash

export CUDA_VISIBLE_DEVICES=0,1

# 多模态模型配置
MODEL_NAME="Qwen/Qwen2-VL-7B-Instruct"
DATASET="coco_caption"
OUTPUT_DIR="output/qwen2-vl-lora"

# 多模态训练
python -m swift.cli.sft \
    --model ${MODEL_NAME} \
    --dataset ${DATASET} \
    --train_type lora \
    --lora_rank 16 \
    --lora_alpha 32 \
    --learning_rate 1e-5 \
    --per_device_train_batch_size 1 \
    --gradient_accumulation_steps 8 \
    --num_train_epochs 3 \
    --max_length 1024 \
    --image_aspect_ratio "pad" \
    --vision_grid_pinpoints 100 \
    --output_dir ${OUTPUT_DIR} \
    --logging_steps 10 \
    --save_steps 200 \
    --save_total_limit 3 \
    --fp16 \
    --gradient_checkpointing \
    --remove_unused_columns false \
    --do_train
```

## 推理示例

### vLLM推理示例

**批量推理** (`examples/infer/vllm/batch_infer.py`)
```python
import time
from swift.llm import infer_main, get_vllm_engine
from swift.llm.template import get_template

def batch_vllm_infer(model_path: str, prompts: list):
    """vLLM批量推理示例"""

    # 加载模型和模板
    engine = get_vllm_engine(
        model_path,
        tensor_parallel_size=2,
        max_num_batched_tokens=8192,
    )

    template = get_template('qwen', engine.tokenizer)

    # 预处理prompts
    processed_prompts = []
    for prompt in prompts:
        messages = [{"role": "user", "content": prompt}]
        input_ids = template.encode_conversations(messages)
        processed_prompts.append(engine.tokenizer.decode(input_ids))

    # vLLM推理
    start_time = time.time()

    from vllm import SamplingParams

    sampling_params = SamplingParams(
        max_tokens=1024,
        temperature=0.7,
        top_p=0.9,
        repetition_penalty=1.1,
    )

    outputs = engine.model.generate(processed_prompts, sampling_params)

    inference_time = time.time() - start_time

    # 处理输出
    results = []
    for i, output in enumerate(outputs):
        results.append({
            "prompt": prompts[i],
            "response": output.outputs[0].text,
            "input_tokens": len(output.prompt_token_ids),
            "output_tokens": len(output.outputs[0].token_ids),
            "finish_reason": output.outputs[0].finish_reason,
        })

    # 统计信息
    total_tokens = sum(r["input_tokens"] + r["output_tokens"] for r in results)
    tokens_per_second = total_tokens / inference_time

    print(f"推理时间: {inference_time:.2f}s")
    print(f"总token数: {total_tokens}")
    print(f"推理速度: {tokens_per_second:.2f} tokens/s")

    return results

# 使用示例
if __name__ == "__main__":
    model_path = "Qwen/Qwen2.5-7B-Instruct"
    prompts = [
        "请介绍一下Python编程语言的特点",
        "解释一下机器学习中的过拟合现象",
        "如何优化深度学习模型的训练速度？",
    ]

    results = batch_vllm_infer(model_path, prompts)

    for result in results:
        print(f"\n问题: {result['prompt']}")
        print(f"回答: {result['response']}")
```

### 流式推理示例

**SGLang流式推理** (`examples/infer/sglang/stream_infer.py`)
```python
import asyncio
import sglang as sgl
from swift.llm import get_sgl_engine

@sgl.function
async def stream_chat(prompt: str, max_tokens: int = 1024):
    """SGLang流式聊天函数"""
    sgl.gen("response", max_tokens=max_tokens)

async def stream_sgl_infer(model_path: str, prompts: list):
    """SGLang流式推理示例"""

    # 加载SGLang引擎
    runtime = sgl.Runtime(
        model_path=model_path,
        tp_size=2,
        mem_fraction_static=0.9,
    )

    print("模型加载完成，开始流式推理...")

    # 流式处理每个prompt
    for i, prompt in enumerate(prompts):
        print(f"\n=== 问题 {i+1}: {prompt} ===")
        print("回答: ", end="", flush=True)

        # 流式生成
        async for text in stream_chat(prompt):
            print(text, end="", flush=True)

        print("\n" + "="*50)

# 使用示例
if __name__ == "__main__":
    model_path = "Qwen/Qwen2.5-7B-Instruct"
    prompts = [
        "请写一个Python函数来计算斐波那契数列",
        "解释一下什么是微服务架构",
        "如何进行有效的代码重构？",
    ]

    asyncio.run(stream_sgl_infer(model_path, prompts))
```

### OpenAI兼容API推理

**API客户端示例** (`examples/infer/api/client.py`)
```python
import requests
import json
import time

class OpenAIClient:
    """OpenAI兼容API客户端"""

    def __init__(self, base_url: str, api_key: str = "EMPTY"):
        self.base_url = base_url.rstrip('/')
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        }

    def chat_completion(self, model: str, messages: list, **kwargs):
        """聊天完成API"""
        url = f"{self.base_url}/v1/chat/completions"

        data = {
            "model": model,
            "messages": messages,
            **kwargs
        }

        response = requests.post(url, headers=self.headers, json=data)
        return response.json()

    def stream_chat(self, model: str, messages: list, **kwargs):
        """流式聊天API"""
        url = f"{self.base_url}/v1/chat/completions"

        data = {
            "model": model,
            "messages": messages,
            "stream": True,
            **kwargs
        }

        response = requests.post(url, headers=self.headers, json=data, stream=True)

        for line in response.iter_lines():
            if line:
                line = line.decode('utf-8')
                if line.startswith('data: '):
                    data_str = line[6:]
                    if data_str != '[DONE]':
                        yield json.loads(data_str)

def main():
    """主函数示例"""
    # API客户端
    client = OpenAIClient("http://localhost:8000")

    # 聊天消息
    messages = [
        {"role": "system", "content": "你是一个有用的AI助手。"},
        {"role": "user", "content": "请介绍一下深度学习的基本概念。"},
    ]

    # 非流式调用
    print("=== 非流式调用 ===")
    start_time = time.time()
    response = client.chat_completion(
        model="qwen2.5-7b",
        messages=messages,
        max_tokens=512,
        temperature=0.7,
    )

    assistant_message = response['choices'][0]['message']['content']
    print(f"回答: {assistant_message}")
    print(f"耗时: {time.time() - start_time:.2f}s")

    # 流式调用
    print("\n=== 流式调用 ===")
    print("回答: ", end="", flush=True)
    start_time = time.time()

    for chunk in client.stream_chat(
        model="qwen2.5-7b",
        messages=messages,
        max_tokens=512,
        temperature=0.7,
    ):
        if chunk['choices'][0]['delta'].get('content'):
            print(chunk['choices'][0]['delta']['content'], end="", flush=True)

    print(f"\n耗时: {time.time() - start_time:.2f}s")

if __name__ == "__main__":
    main()
```

## 部署示例

### FastAPI服务部署

**API服务器** (`examples/deploy/api/server.py`)
```python
import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Dict, List, Optional, Union

import torch
import uvicorn
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from swift.llm import get_vllm_engine, get_template
from swift.llm.model import get_default_template_type

# 日志配置
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 全局变量
model_engine = None
chat_template = None

class ChatMessage(BaseModel):
    role: str = Field(..., description="消息角色，如 'user' 或 'assistant'")
    content: str = Field(..., description="消息内容")

class ChatCompletionRequest(BaseModel):
    model: str = Field(..., description="模型名称")
    messages: List[ChatMessage] = Field(..., description="对话消息列表")
    max_tokens: Optional[int] = Field(2048, description="最大生成token数")
    temperature: Optional[float] = Field(0.7, description="生成温度")
    top_p: Optional[float] = Field(0.9, description="Top-p采样")
    stream: Optional[bool] = Field(False, description="是否流式返回")

class ChatCompletionChoice(BaseModel):
    index: int
    message: ChatMessage
    finish_reason: str

class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[ChatCompletionChoice]
    usage: Dict[str, int]

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global model_engine, chat_template

    # 启动时加载模型
    logger.info("正在加载模型...")
    model_path = "Qwen/Qwen2.5-7B-Instruct"

    try:
        model_engine = get_vllm_engine(
            model_path,
            tensor_parallel_size=2,
            max_num_batched_tokens=8192,
        )

        template_type = get_default_template_type(model_path)
        chat_template = get_template(template_type, model_engine.tokenizer)

        logger.info("模型加载完成")
    except Exception as e:
        logger.error(f"模型加载失败: {e}")
        raise

    yield

    # 关闭时清理资源
    logger.info("正在清理模型资源...")
    if model_engine:
        del model_engine
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    logger.info("资源清理完成")

# 创建FastAPI应用
app = FastAPI(
    title="Swift LLM API Server",
    description="基于Swift框架的大语言模型推理服务",
    version="1.0.0",
    lifespan=lifespan,
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "model_loaded": model_engine is not None,
        "template_loaded": chat_template is not None,
        "timestamp": int(time.time()),
    }

@app.post("/v1/chat/completions", response_model=ChatCompletionResponse)
async def chat_completions(request: ChatCompletionRequest):
    """OpenAI兼容的聊天完成API"""
    if not model_engine or not chat_template:
        raise HTTPException(status_code=503, detail="模型未加载")

    try:
        # 转换消息格式
        conversations = [
            {"role": msg.role, "content": msg.content}
            for msg in request.messages
        ]

        # 使用模板编码
        input_ids = chat_template.encode_conversations(conversations)
        prompt = model_engine.tokenizer.decode(input_ids)

        # 生成参数
        from vllm import SamplingParams

        sampling_params = SamplingParams(
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            top_p=request.top_p,
            repetition_penalty=1.1,
        )

        # 生成响应
        outputs = model_engine.model.generate([prompt], sampling_params)
        output = outputs[0]

        # 构建响应
        response = ChatCompletionResponse(
            id=f"chatcmpl-{asyncio.current_task().get_name()}",
            created=int(time.time()),
            model=request.model,
            choices=[
                ChatCompletionChoice(
                    index=0,
                    message=ChatMessage(
                        role="assistant",
                        content=output.outputs[0].text,
                    ),
                    finish_reason=output.outputs[0].finish_reason,
                )
            ],
            usage={
                "prompt_tokens": len(input_ids),
                "completion_tokens": len(output.outputs[0].token_ids),
                "total_tokens": len(input_ids) + len(output.outputs[0].token_ids),
            }
        )

        return response

    except Exception as e:
        logger.error(f"生成失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        workers=1,
        log_level="info",
    )
```

### Docker部署

**Dockerfile示例** (`examples/deploy/docker/Dockerfile`)
```dockerfile
# 使用官方PyTorch镜像作为基础
FROM pytorch/pytorch:2.1.0-cuda12.1-cudnn8-devel

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    git \
    wget \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 复制requirements文件
COPY requirements.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 安装ms-swift
RUN pip install ms-swift[all]

# 复制应用代码
COPY . .

# 设置环境变量
ENV PYTHONPATH="${PYTHONPATH}:/app"
ENV CUDA_VISIBLE_DEVICES=0

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# 启动命令
CMD ["python", "server.py"]
```

**Docker Compose配置** (`examples/deploy/docker/docker-compose.yml`)
```yaml
version: '3.8'

services:
  swift-llm:
    build:
      context: ../../..
      dockerfile: examples/deploy/docker/Dockerfile
    ports:
      - "8000:8000"
    environment:
      - CUDA_VISIBLE_DEVICES=0
      - PYTHONPATH=/app
    volumes:
      - ./models:/app/models:ro
      - ./configs:/app/configs:ro
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
    depends_on:
      - swift-llm
    restart: unless-stopped

volumes:
  models:
    driver: local
  configs:
    driver: local
```

## YAML配置示例

### 训练配置
**SFT配置** (`examples/yaml/sft_config.yaml`)
```yaml
# 模型配置
model: "Qwen/Qwen2.5-7B-Instruct"
template: "qwen"

# 数据配置
dataset: "alpaca_zh"
val_dataset: "alpaca_zh"

# 训练配置
train_type: "lora"
learning_rate: 5e-5
batch_size: 2
gradient_accumulation_steps: 8
num_train_epochs: 3
max_length: 2048

# LoRA配置
lora_rank: 16
lora_alpha: 32
lora_dropout: 0.1
target_modules: ["q_proj", "k_proj", "v_proj", "o_proj"]

# 输出配置
output_dir: "output/qwen2.5-7b-lora"
logging_steps: 10
save_steps: 500
save_total_limit: 3

# 优化配置
fp16: true
gradient_checkpointing: true
deepspeed_config: "configs/deepspeed_zero2.json"

# 评估配置
eval_steps: 500
load_best_model_at_end: true
metric_for_best_model: "eval_loss"
greater_is_better: false

# 其他配置
report_to: "tensorboard"
run_name: "qwen2.5-lora-alpaca"
dataloader_num_workers: 4
remove_unused_columns: false
```

### 推理配置
**vLLM推理配置** (`examples/yaml/vllm_infer_config.yaml`)
```yaml
# 模型配置
model: "output/qwen2.5-7b-lora"
base_model: "Qwen/Qwen2.5-7B-Instruct"

# 推理引擎配置
infer_backend: "vllm"

# vLLM配置
vllm_config:
  tensor_model_parallel_size: 2
  max_num_batched_tokens: 8192
  gpu_memory_utilization: 0.9
  trust_remote_code: true

# 生成配置
generation_config:
  max_new_tokens: 1024
  temperature: 0.7
  top_p: 0.9
  repetition_penalty: 1.1
  do_sample: true

# 模板配置
template: "qwen"

# 输出配置
output_dir: "output/infer_results"
```

---

*此指南专门针对Swift示例代码的开发。对于其他模块，请参考相应的专门CLAUDE.md文件。*