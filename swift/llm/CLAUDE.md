# Swift LLM 组件指南

本文件为 Claude Code 在处理 Swift LLM 组件代码时提供专门指导。

## 模型注册系统

### 模型注册模式

**模型注册装饰器** (`swift/llm/model/__init__.py`)
```python
from swift.llm.model import register_model, LLMModel

@register_model('qwen2.5')
class Qwen25Model(LLMModel):
    """Qwen2.5模型配置"""
    model_type = 'qwen'
    template = 'qwen'
    support_flash_attn = True
    support_gradient_checkpointing = True
    default_lora_modules = ['q_proj', 'k_proj', 'v_proj', 'o_proj']
    default_lora_r = 16
    default_lora_alpha = 32

    @classmethod
    def get_config(cls, model_path: str):
        """获取模型配置"""
        config = AutoConfig.from_pretrained(model_path)
        return {
            'hidden_size': config.hidden_size,
            'num_attention_heads': config.num_attention_heads,
            'num_hidden_layers': config.num_hidden_layers,
        }
```

### 多模态模型注册

**多模态模型基类** (`swift/llm/model/multimodal.py`)
```python
@register_model('qwen-vl')
class QwenVLModel(MultiModalModel):
    """Qwen视觉语言模型"""
    modalities = ['text', 'image']
    image_processor = AutoImageProcessor.from_pretrained(...)
    text_processor = AutoTokenizer.from_pretrained(...)

    def __init__(self, model_path: str, **kwargs):
        super().__init__(model_path, **kwargs)
        self.vision_model = AutoModel.from_pretrained(model_path)
        self.language_model = AutoModelForCausalLM.from_pretrained(model_path)

    def preprocess_data(self, data):
        """多模态数据预处理"""
        images = self.image_processor(data['images'], return_tensors='pt')
        texts = self.text_processor(data['texts'], return_tensors='pt')
        return {'images': images, 'texts': texts}
```

### 模型配置文件

**模型配置模板** (`swift/llm/model/configs/qwen2.5.json`)
```json
{
    "model_name": "qwen2.5",
    "model_type": "qwen",
    "template": "qwen",
    "architecture": "causal_lm",
    "support_flash_attn": true,
    "support_gradient_checkpointing": true,
    "max_position_embeddings": 32768,
    "default_lora": {
        "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        "r": 16,
        "lora_alpha": 32,
        "lora_dropout": 0.1
    },
    "quantization": {
        "support_bitsandbytes": true,
        "support_gptq": true,
        "support_awq": true
    },
    "inference_backends": ["pytorch", "vllm", "sglang", "lmdeploy"]
}
```

## 模板系统

### 对话模板

**模板基类** (`swift/llm/template/base.py`)
```python
class ChatTemplate:
    def __init__(self, tokenizer, special_tokens=None):
        self.tokenizer = tokenizer
        self.special_tokens = special_tokens or {}

    def encode_conversations(self, conversations):
        """编码对话历史"""
        raise NotImplementedError

    def decode_response(self, token_ids):
        """解码响应"""
        raise NotImplementedError
```

**Qwen模板示例** (`swift/llm/template/qwen.py`)
```python
class QwenTemplate(ChatTemplate):
    def encode_conversations(self, conversations):
        """Qwen对话模板"""
        messages = []
        for conversation in conversations:
            if conversation['role'] == 'user':
                messages.append(f"<|im_start|>user\n{conversation['content']}<|im_end|>")
            elif conversation['role'] == 'assistant':
                messages.append(f"<|im_start|>assistant\n{conversation['content']}<|im_end|>")

        # 添加系统提示
        system_prompt = self.special_tokens.get('system_prompt', '')
        if system_prompt:
            messages.insert(0, f"<|im_start|>system\n{system_prompt}<|im_end|>")

        # 结束标记
        messages.append("<|im_start|>assistant\n")

        # 编码为token
        text = ''.join(messages)
        return self.tokenizer.encode(text)

    def get_response_start_tokens(self):
        """获取响应开始token"""
        return self.tokenizer.encode("<|im_start|>assistant\n", add_special_tokens=False)
```

### 多模态模板

**视觉语言模板** (`swift/llm/template/vision.py`)
```python
class VisionLanguageTemplate(ChatTemplate):
    def __init__(self, tokenizer, image_processor):
        super().__init__(tokenizer)
        self.image_processor = image_processor
        self.image_token = "<image>"

    def encode_conversations(self, conversations):
        """多模态对话编码"""
        processed_data = []
        for conversation in conversations:
            content = conversation['content']
            images = content.get('images', [])
            text = content.get('text', '')

            # 处理图像占位符
            if images:
                # 在文本中插入图像token
                image_placeholder = self.image_token * len(images)
                text = f"{image_placeholder}\n{text}"

                # 处理图像
                processed_images = self.image_processor(
                    images,
                    return_tensors='pt'
                )
            else:
                processed_images = None

            processed_data.append({
                'text': text,
                'images': processed_images,
                'role': conversation['role']
            })

        return self.encode_multimodal_conversations(processed_data)
```

## 推理引擎

### 推理引擎抽象

**推理引擎基类** (`swift/llm/infer/base.py`)
```python
from abc import ABC, abstractmethod

class InferenceEngine(ABC):
    def __init__(self, model_path: str, **kwargs):
        self.model_path = model_path
        self.model = None
        self.tokenizer = None

    @abstractmethod
    def load_model(self):
        """加载模型"""
        pass

    @abstractmethod
    def generate(self, prompts: Union[str, List[str]], **kwargs):
        """生成文本"""
        pass

    @abstractmethod
    def stream_generate(self, prompts: Union[str, List[str]], **kwargs):
        """流式生成"""
        pass
```

### vLLM引擎实现

**vLLM推理引擎** (`swift/llm/infer/vllm_engine.py`)
```python
from vllm import LLM, SamplingParams
from swift.llm.infer.base import InferenceEngine

class VLLMEngine(InferenceEngine):
    def __init__(self, model_path: str, **kwargs):
        super().__init__(model_path, **kwargs)
        self.tensor_parallel_size = kwargs.get('tensor_parallel_size', 1)
        self.max_num_batched_tokens = kwargs.get('max_num_batched_tokens', 8192)

    def load_model(self):
        """使用vLLM加载模型"""
        self.model = LLM(
            model=self.model_path,
            tensor_parallel_size=self.tensor_parallel_size,
            max_num_batched_tokens=self.max_num_batched_tokens,
            trust_remote_code=True,
        )
        self.tokenizer = self.model.get_tokenizer()

    def generate(self, prompts: Union[str, List[str]],
                 max_tokens: int = 2048,
                 temperature: float = 0.7,
                 top_p: float = 0.9,
                 **kwargs):
        """批量生成"""
        sampling_params = SamplingParams(
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            **kwargs
        )

        outputs = self.model.generate(prompts, sampling_params)

        results = []
        for output in outputs:
            results.append({
                'prompt': output.prompt,
                'text': output.outputs[0].text,
                'finish_reason': output.outputs[0].finish_reason,
                'token_ids': output.outputs[0].token_ids,
            })

        return results

    def stream_generate(self, prompts: Union[str, List[str]], **kwargs):
        """流式生成"""
        sampling_params = SamplingParams(**kwargs)

        for request_id, output in self.model.generate(
            prompts, sampling_params, use_tqdm=False
        ):
            yield {
                'request_id': request_id,
                'text': output.text,
                'finished': output.finished,
            }
```

### SGLang引擎实现

**SGLang推理引擎** (`swift/llm/infer/sglang_engine.py`)
```python
import sglang as sgl
from swift.llm.infer.base import InferenceEngine

class SGLangEngine(InferenceEngine):
    def __init__(self, model_path: str, **kwargs):
        super().__init__(model_path, **kwargs)
        self.tp_size = kwargs.get('tensor_parallel_size', 1)
        self.mem_fraction_static = kwargs.get('mem_fraction_static', 0.9)

    @sgl.function
    def generate_chat(self, prompt: str, max_tokens: int = 2048):
        """SGLang生成函数"""
        sgl.gen("response", max_tokens=max_tokens)

    def load_model(self):
        """使用SGLang加载模型"""
        runtime = sgl.Runtime(
            model_path=self.model_path,
            tp_size=self.tp_size,
            mem_fraction_static=self.mem_fraction_static,
        )
        self.model = runtime
        self.tokenizer = runtime.tokenizer

    def generate(self, prompts: Union[str, List[str]], **kwargs):
        """SGLang生成"""
        if isinstance(prompts, str):
            prompts = [prompts]

        results = []
        for prompt in prompts:
            output = self.generate_chat(prompt, **kwargs)
            results.append({
                'prompt': prompt,
                'text': output['response'],
                'finish_reason': 'length',
            })

        return results
```

## 数据处理

### 数据集注册

**数据集注册系统** (`swift/llm/dataset/register.py`)
```python
from swift.llm.dataset import register_dataset, DatasetProcessor

@register_dataset('alpaca')
class AlpacaDataset(DatasetProcessor):
    """Alpaca数据集处理器"""

    def load_data(self, data_path: str):
        """加载原始数据"""
        with open(data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data

    def preprocess(self, raw_data):
        """预处理数据"""
        processed_data = []
        for example in raw_data:
            # 构建对话格式
            conversation = [
                {"role": "user", "content": example["instruction"]},
                {"role": "assistant", "content": example["output"]},
            ]

            # 添加输入如果有
            if example.get("input"):
                conversation[0]["content"] = f"{example['instruction']}\n\n输入：{example['input']}"

            processed_data.append({
                'conversations': conversation,
                'source': 'alpaca',
            })

        return processed_data

    def tokenize(self, processed_data, tokenizer, template):
        """分词处理"""
        tokenized_data = []
        for item in processed_data:
            # 使用模板编码对话
            input_ids = template.encode_conversations(item['conversations'])

            # 提取响应起始位置
            response_start = template.get_response_start_tokens()

            tokenized_data.append({
                'input_ids': input_ids,
                'labels': input_ids.copy(),  # 用于计算损失
                'attention_mask': [1] * len(input_ids),
                'response_start': len(response_start),
            })

        return tokenized_data
```

### 多模态数据处理

**多模态数据集处理器** (`swift/llm/dataset/multimodal.py`)
```python
@register_dataset('coco-caption')
class COCOCaptionDataset(DatasetProcessor):
    """COCO图像描述数据集"""

    def __init__(self, image_processor, tokenizer):
        self.image_processor = image_processor
        self.tokenizer = tokenizer

    def load_data(self, data_path: str, image_dir: str):
        """加载图像和文本数据"""
        # 加载标注文件
        with open(data_path, 'r') as f:
            annotations = json.load(f)

        data = []
        for ann in annotations:
            image_path = os.path.join(image_dir, ann['image_id'] + '.jpg')

            data.append({
                'image_path': image_path,
                'caption': ann['caption'],
                'image_id': ann['image_id'],
            })

        return data

    def preprocess(self, raw_data):
        """多模态数据预处理"""
        processed_data = []
        for item in raw_data:
            # 加载和预处理图像
            image = Image.open(item['image_path']).convert('RGB')
            processed_image = self.image_processor(
                image,
                return_tensors='pt'
            )

            # 构建多模态对话
            conversation = [
                {
                    "role": "user",
                    "content": {
                        "images": [image],
                        "text": "请描述这张图片"
                    }
                },
                {
                    "role": "assistant",
                    "content": item['caption']
                }
            ]

            processed_data.append({
                'conversations': conversation,
                'image_features': processed_image,
                'image_id': item['image_id'],
            })

        return processed_data
```

### 数据批处理

**多模态数据整理器** (`swift/llm/dataset/collator.py`)
```python
class MultimodalDataCollator:
    def __init__(self, tokenizer, template, pad_to_multiple_of=None):
        self.tokenizer = tokenizer
        self.template = template
        self.pad_to_multiple_of = pad_to_multiple_of

    def __call__(self, batch):
        """批处理数据"""
        input_ids = []
        attention_mask = []
        labels = []
        images = []

        # 收集所有序列长度
        max_length = max(len(item['input_ids']) for item in batch)

        for item in batch:
            # 填充序列
            pad_length = max_length - len(item['input_ids'])

            input_ids.append(item['input_ids'] + [self.tokenizer.pad_token_id] * pad_length)
            attention_mask.append([1] * len(item['input_ids']) + [0] * pad_length)
            labels.append(item['labels'] + [-100] * pad_length)

            # 多模态数据
            if 'images' in item:
                images.append(item['images'])

        return {
            'input_ids': torch.tensor(input_ids),
            'attention_mask': torch.tensor(attention_mask),
            'labels': torch.tensor(labels),
            'images': torch.cat(images) if images else None,
        }
```

## 性能优化

### 模型量化

**量化工具** (`swift/llm/quantization/`)
```python
from swift.llm.quantization import quantize_model

# AWQ量化
awq_config = {
    'w_bit': 4,
    'q_group_size': 128,
    'version': 'GEMM',
}

quantized_model = quantize_model(
    model,
    quant_method='awq',
    calibration_dataset=calibration_data,
    config=awq_config,
)

# GPTQ量化
gptq_config = {
    'bits': 4,
    'group_size': 128,
    'desc_act': False,
}

quantized_model = quantize_model(
    model,
    quant_method='gptq',
    calibration_dataset=calibration_data,
    config=gptq_config,
)
```

### KV缓存优化

**KV缓存管理** (`swift/llm/infer/cache.py`)
```python
class KVCacheManager:
    def __init__(self, max_cache_size: int = 4096):
        self.max_cache_size = max_cache_size
        self.cache = {}

    def get_cache(self, request_id: str):
        """获取请求的KV缓存"""
        return self.cache.get(request_id)

    def update_cache(self, request_id: str, key_cache, value_cache):
        """更新KV缓存"""
        self.cache[request_id] = {
            'key_cache': key_cache,
            'value_cache': value_cache,
            'length': key_cache.shape[-2],
        }

        # 清理过期缓存
        self._cleanup_cache()

    def _cleanup_cache(self):
        """清理过大的缓存"""
        total_length = sum(cache['length'] for cache in self.cache.values())
        if total_length > self.max_cache_size:
            # 清理最老的缓存项
            oldest_key = min(self.cache.keys(),
                            key=lambda k: self.cache[k]['length'])
            del self.cache[oldest_key]
```

### 动态批处理

**动态批处理引擎** (`swift/llm/infer/dynamic_batch.py`)
```python
class DynamicBatchProcessor:
    def __init__(self, engine: InferenceEngine, max_batch_size: int = 8):
        self.engine = engine
        self.max_batch_size = max_batch_size
        self.pending_requests = []
        self.processing = False

    async def add_request(self, request_id: str, prompt: str, **kwargs):
        """添加请求到批处理队列"""
        request = {
            'id': request_id,
            'prompt': prompt,
            'kwargs': kwargs,
            'timestamp': time.time(),
        }

        self.pending_requests.append(request)

        # 触发批处理
        if not self.processing:
            asyncio.create_task(self._process_batch())

    async def _process_batch(self):
        """处理当前批次"""
        self.processing = True

        try:
            while self.pending_requests:
                # 收集批次
                batch = []
                batch_size = 0

                # 根据序列长度智能批处理
                self.pending_requests.sort(key=lambda x: len(x['prompt']))

                while (self.pending_requests and
                       len(batch) < self.max_batch_size):
                    request = self.pending_requests.pop(0)

                    # 检查是否可以加入当前批次
                    current_seq_len = len(request['prompt'])
                    if batch_size + current_seq_len <= self.max_batch_tokens:
                        batch.append(request)
                        batch_size += current_seq_len

                # 处理批次
                if batch:
                    await self._process_batch_requests(batch)

        finally:
            self.processing = False
```

## 模型服务

### OpenAI兼容API

**OpenAI兼容服务** (`swift/llm/server/openai_api.py`)
```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional

class ChatCompletionRequest(BaseModel):
    model: str
    messages: List[dict]
    max_tokens: Optional[int] = 2048
    temperature: Optional[float] = 0.7
    stream: Optional[bool] = False

class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[dict]
    usage: dict

app = FastAPI(title="Swift LLM API")

@app.post("/v1/chat/completions")
async def chat_completions(request: ChatCompletionRequest):
    """OpenAI兼容的聊天完成API"""
    try:
        # 转换消息格式为内部格式
        conversations = []
        for msg in request.messages:
            conversations.append({
                'role': msg['role'],
                'content': msg['content'],
            })

        # 使用模板编码
        input_ids = template.encode_conversations(conversations)
        prompt = tokenizer.decode(input_ids)

        # 生成响应
        if request.stream:
            return StreamingResponse(
                generate_stream(prompt, **request.dict()),
                media_type="text/plain"
            )
        else:
            result = engine.generate(prompt, **request.dict())

            # 转换为OpenAI格式
            return ChatCompletionResponse(
                id=f"chatcmpl-{uuid.uuid4().hex[:8]}",
                created=int(time.time()),
                model=request.model,
                choices=[{
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": result['text'],
                    },
                    "finish_reason": result['finish_reason'],
                }],
                usage={
                    "prompt_tokens": len(input_ids),
                    "completion_tokens": result.get('token_count', 0),
                    "total_tokens": len(input_ids) + result.get('token_count', 0),
                }
            )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

### 模型健康检查

**健康检查端点** (`swift/llm/server/health.py`)
```python
from psutil import virtual_memory, cpu_percent
import torch

@app.get("/health")
async def health_check():
    """系统健康检查"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "system": {
            "memory_usage": virtual_memory().percent,
            "cpu_usage": cpu_percent(),
            "gpu_memory": torch.cuda.memory_allocated() / 1024**3 if torch.cuda.is_available() else 0,
        },
        "model": {
            "model_path": engine.model_path,
            "model_loaded": engine.model is not None,
            "tokenizer_loaded": engine.tokenizer is not None,
        }
    }

@app.get("/metrics")
async def get_metrics():
    """详细性能指标"""
    return {
        "inference_stats": engine.get_stats(),
        "cache_stats": engine.cache_manager.get_stats(),
        "queue_stats": engine.batch_processor.get_stats(),
    }
```

---

*此指南专门针对Swift LLM组件的开发。对于其他模块，请参考相应的专门CLAUDE.md文件。*