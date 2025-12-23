# Swift 核心框架指南

本文件为 Claude Code 在处理 Swift 核心框架代码时提供专门指导。

## 模块职责

### trainers/ - 训练基础设施
负责所有训练相关功能的核心模块：
- **基础训练器**: `Trainer`, `Seq2SeqTrainer`, `EmbeddingTrainer`, `RerankerTrainer`
- **RLHF训练器**: DPO, PPO, GRPO, KTO, CPO, ORPO, GKD, 奖励模型
- **分布式训练**: DeepSpeed ZeRO1/2/3, FSDP, Megatron并行
- **训练参数**: 全面的配置系统

**开发原则**:
- 继承基础训练器实现新的训练类型
- 保持训练参数的一致性
- 支持混合精度和梯度累积
- 实现检查点保存和恢复

### llm/ - 大语言模型组件
处理大语言模型的核心功能：
- **model/**: 600+模型注册和配置
- **infer/**: 多引擎推理支持（vLLM, SGLang, LMDeploy）
- **dataset/**: 150+数据集和预处理
- **template/**: 模型特定的对话模板

**模型注册模式**:
```python
# 在 swift/llm/model/ 中注册新模型
@register_model('qwen2.5')
class Qwen25Model(LLMModel):
    model_type = 'qwen'
    template = 'qwen'
    support_flash_attn = True
    # ... 其他配置
```

### tuners/ - 微调方法
实现参数高效的微调技术：
- **LoRA系列**: LoRA, QLoRA, DoRA, LoRA+, AdaLoRA
- **高级技术**: LongLoRA, LLaMA-Pro, GaLore, Q-GaLore, LISA, UnSloth
- **提示学习**: Prefix tuning, P-tuning, Prompt encoder
- **自定义方法**: ReFT, FourierFt, ResTuning, SCETuning

**添加新微调方法**:
```python
# 在 swift/tuners/ 中实现新的微调方法
class CustomTuner(BaseTuner):
    def __init__(self, config):
        super().__init__(config)
        self.setup_custom_layers()

    def forward(self, x):
        # 实现自定义前向传播
        return x
```

### cli/ - 命令行接口
统一的所有操作的命令行入口：
- **命令**: `pt`, `sft`, `infer`, `deploy`, `eval`, `export`, `rlhf`, `sample`, `web-ui`
- **参数解析**: 统一的参数处理和验证
- **配置支持**: YAML配置文件支持
- **Megatron集成**: 高性能并行训练

**添加新命令**:
```python
# 在 swift/cli/ 中添加新的CLI命令
@swift_command('custom_command')
def custom_command_func(args):
    # 实现命令逻辑
    pass
```

## 核心架构模式

### 统一配置系统
```python
# 使用统一的训练参数类
from swift.trainers import TrainingArguments

args = TrainingArguments(
    model_name_or_path='Qwen/Qwen2.5-7B-Instruct',
    dataset='custom_dataset',
    learning_rate=5e-5,
    per_device_train_batch_size=2,
    gradient_accumulation_steps=8,
    num_train_epochs=3,
)
```

### 模型模板系统
```python
# 模型特定模板配置
from swift.llm.template import get_template

template = get_template('qwen', tokenizer)
messages = template.encode conversations(conversations)
```

### 推理引擎抽象
```python
# 统一的推理接口
from swift.llm.infer import get_infer_engine

engine = get_infer_engine('vllm', model_path, args)
result = engine.infer(prompt, **kwargs)
```

## 开发最佳实践

### 代码组织
- 每个子模块保持独立的`__init__.py`暴露公共API
- 使用工厂模式创建训练器、推理引擎等
- 实现抽象基类定义接口契约
- 保持向后兼容性

### 错误处理
```python
# 统一的错误处理模式
from swift.utils import logger

try:
    result = dangerous_operation()
except Exception as e:
    logger.error(f"Operation failed: {e}")
    raise SwiftError(f"Failed to process: {e}") from e
```

### 配置验证
```python
# 参数验证模式
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class SwiftConfig:
    model_name_or_path: str
    dataset: str
    learning_rate: float = 5e-5
    batch_size: int = 2
    max_length: Optional[int] = field(default=None, metadata={
        'help': 'Maximum sequence length for tokenization'
    })

    def __post_init__(self):
        if self.learning_rate <= 0:
            raise ValueError("learning_rate must be positive")
```

### 内存管理
```python
# 内存优化模式
def train_with_memory_optimization():
    # 使用梯度检查点
    model.gradient_checkpointing_enable()

    # 使用混合精度
    from torch.cuda.amp import autocast
    with autocast():
        outputs = model(inputs)

    # 清理GPU缓存
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
```

## 分布式训练指南

### DeepSpeed集成
```python
# DeepSpeed ZeRO配置
deepspeed_config = {
    "train_batch_size": 32,
    "gradient_accumulation_steps": 8,
    "optimizer": {
        "type": "AdamW",
        "params": {
            "lr": 5e-5,
        }
    },
    "zero_optimization": {
        "stage": 2,
        "offload_optimizer": {
            "device": "cpu"
        }
    }
}
```

### Megatron并行
```python
# Megatron配置（通过Mcore-Bridge简化）
megatron_args = {
    'tensor_model_parallel_size': 2,
    'pipeline_model_parallel_size': 1,
    'use_distributed_optimizer': True,
}
```

## 模型集成

### 添加新模型支持
1. **模型注册**: 在`swift/llm/model/`中添加模型类
2. **配置文件**: 创建模型特定的配置文件
3. **模板支持**: 添加对话模板
4. **预处理**: 实现模型特定的数据预处理
5. **测试**: 添加注册和推理测试

### 多模态模型
```python
# 多模态模型注册示例
@register_model('qwen-vl')
class QwenVLModel(MultiModalModel):
    modalities = ['text', 'image']
    image_processor = AutoImageProcessor.from_pretrained(...)
    text_processor = AutoTokenizer.from_pretrained(...)

    def preprocess_data(self, data):
        # 处理图像和文本数据
        images = self.image_processor(data['images'])
        texts = self.text_processor(data['texts'])
        return {'images': images, 'texts': texts}
```

## 性能优化

### 训练优化
- **梯度累积**: 大batch size在内存受限设备上
- **混合精度**: 使用FP16/BF16减少内存使用
- **动态批处理**: 变长序列的高效处理
- **数据预取**: 异步数据加载减少训练等待

### 推理优化
- **张量并行**: 多GPU推理大模型
- **动态批处理**: 合并请求提高吞吐量
- **KV缓存优化**: 长序列的高效处理
- **量化支持**: AWQ/GPTQ模型部署

## 测试指南

### 单元测试
```python
# 在 tests/swift/ 中添加单元测试
import unittest
from swift.trainers import Trainer

class TestTrainer(unittest.TestCase):
    def setUp(self):
        self.trainer = Trainer(model_config, training_args)

    def test_train_step(self):
        batch = self._create_test_batch()
        loss = self.trainer.train_step(batch)
        self.assertIsInstance(loss, torch.Tensor)
```

### 集成测试
- 端到端训练测试
- 模型注册和推理测试
- 多GPU分布式训练测试
- 配置文件解析测试

## 调试指南

### 常见问题
1. **内存不足**: 使用梯度检查点、减少batch size、启用CPU卸载
2. **速度慢**: 检查数据加载、使用混合精度、优化数据预处理
3. **分布式失败**: 检查网络连接、环境变量设置
4. **模型不兼容**: 检查模型注册、模板配置、预处理

### 调试工具
```python
# 使用Swift的调试工具
from swift.utils import set_random_seed, logger

# 设置随机种子保证可复现性
set_random_seed(42)

# 启用详细日志
logger.set_level('DEBUG')

# 性能分析
from swift.utils.profiler import profile_training

with profile_training():
    trainer.train()
```

## 文档和示例

### API文档
- 所有公共API使用docstring
- 参数类型和返回值清晰说明
- 包含使用示例

### 示例代码
- 在`examples/`中提供完整示例
- 涵盖主要使用场景
- 包含最佳实践说明

---

*此指南专门针对Swift核心框架的开发。对于其他模块，请参考相应的专门CLAUDE.md文件。*