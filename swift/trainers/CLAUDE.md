# Swift 训练子系统指南

本文件为 Claude Code 在处理 Swift 训练子系统代码时提供专门指导。

## 核心训练器架构

### 基础训练器类

**BaseTrainer** (`swift/trainers/base_trainer.py`)
- 所有训练器的基类
- 提供训练循环的核心逻辑
- 处理检查点保存/恢复、梯度累积、混合精度

**关键方法**:
```python
class BaseTrainer:
    def train_step(self, batch):
        """单步训练逻辑"""
        raise NotImplementedError

    def evaluate(self, eval_dataset):
        """评估逻辑"""
        pass

    def save_checkpoint(self, checkpoint_dir):
        """保存检查点"""
        pass

    def load_checkpoint(self, checkpoint_dir):
        """加载检查点"""
        pass
```

### SFT训练器

**SFTTrainer** (`swift/trainers/sft_trainer.py`)
- 监督微调的主要训练器
- 支持多种微调方法（LoRA, QLoRA, DoRA等）
- 处理多轮对话和长文本

**使用模式**:
```python
from swift.trainers import SFTTrainer, SFTArguments

# 配置SFT参数
args = SFTArguments(
    model_name_or_path='Qwen/Qwen2.5-7B-Instruct',
    dataset='custom_dataset',
    train_type='lora',  # lora, qlora, full
    learning_rate=5e-5,
    per_device_train_batch_size=2,
    gradient_accumulation_steps=8,
)

# 创建训练器
trainer = SFTTrainer(
    model=args.model_name_or_path,
    args=args,
    train_dataset=train_data,
    eval_dataset=eval_data,
    tokenizer=tokenizer,
)

# 开始训练
trainer.train()
```

### RLHF训练器

**RLHFTrainer** (`swift/trainers/rlhf_trainer.py`)
- 人类反馈强化学习的基础类
- 支持多种RLHF算法（DPO, PPO, GRPO等）

**支持算法**:
- **DPO**: Direct Preference Optimization
- **PPO**: Proximal Policy Optimization
- **GRPO**: Group Relative Policy Optimization
- **KTO**: Kahneman-Tversky Optimization
- **CPO**: Constrained Preference Optimization
- **ORPO**: Odds Ratio Preference Optimization

```python
from swift.trainers import RLHFTrainer, RLHFArguments

# DPO训练配置
args = RLHFArguments(
    model_name_or_path='Qwen/Qwen2.5-7B-Instruct',
    dataset='preference_dataset',
    rlhf_type='dpo',
    learning_rate=1e-6,
    beta=0.1,  # DPO beta参数
)

trainer = RLHFTrainer(
    model=model,
    ref_model=reference_model,
    args=args,
    train_dataset=preference_data,
)
trainer.train()
```

## 微调方法实现

### LoRA系列微调

**LoRATrainer** (`swift/trainers/lorat/train.py`)
```python
# LoRA配置示例
lora_config = {
    'target_modules': ['q_proj', 'v_proj', 'k_proj', 'o_proj'],
    'r': 16,  # LoRA rank
    'lora_alpha': 32,
    'lora_dropout': 0.1,
    'task_type': 'CAUSAL_LM',
}

# QLoRA配置
qlora_config = lora_config.copy()
qlora_config.update({
    'load_in_4bit': True,
    'bnb_4bit_compute_dtype': torch.float16,
    'bnb_4bit_quant_type': 'nf4',
})
```

### 高级微调技术

**GaLore** - 梯度低秩分解优化
```python
from swift.tuners import GaLoreConfig

galore_config = GaLoreConfig(
    rank=128,  # 梯度分解的rank
    proj_type='std',  # 投影类型
    galore_scale=1.0,
)
```

**DoRA** - 权重分解优化
```python
from swift.tuners import DoRAConfig

dora_config = DoRAConfig(
    target_modules=['q_proj', 'v_proj'],
    r=16,
    lora_alpha=32,
    use_dora=True,  # 启用DoRA
)
```

## 分布式训练

### DeepSpeed集成

**DeepSpeedTrainer** (`swift/trainers/deepspeed_trainer.py`)
```python
# DeepSpeed ZeRO配置
deepspeed_config = {
    "train_batch_size": 32,
    "gradient_accumulation_steps": 8,
    "zero_optimization": {
        "stage": 2,
        "offload_optimizer": {
            "device": "cpu",
            "pin_memory": True
        },
        "overlap_comm": True,
        "contiguous_gradients": True,
        "sub_group_size": 1e9,
        "reduce_bucket_size": "auto",
        "stage3_prefetch_bucket_size": "auto",
        "stage3_param_persistence_threshold": "auto",
        "stage3_max_live_parameters": 1e9,
        "stage3_max_reuse_distance": 1e9,
    }
}
```

### FSDP训练
```python
from swift.trainers import FSDPTrainer

# FSDP配置
fsdp_config = {
    "backward_prefetch": "backward_pre",
    "forward_prefetch": False,
    "use_orig_params": False,
    "sync_module_states": True,
}
```

### Megatron并行训练

**MegatronTrainer** (`swift/trainers/megatron_trainer.py`)
```python
# Megatron配置（通过Mcore-Bridge简化）
megatron_config = {
    'tensor_model_parallel_size': 2,
    'pipeline_model_parallel_size': 1,
    'use_distributed_optimizer': True,
    'sequence_parallel': True,
    'world_size': 8,
    'global_batch_size': 32,
    'micro_batch_size': 2,
}
```

## 训练优化技术

### 内存优化

**梯度检查点**
```python
from swift.trainers import GradientCheckpointing

# 启用梯度检查点减少内存使用
trainer = SFTTrainer(
    model=model,
    args=args,
    gradient_checkpointing=True,
)
```

**CPU卸载**
```python
# DeepSpeed CPU卸载配置
cpu_offload_config = {
    "zero_optimization": {
        "stage": 3,
        "offload_param": {
            "device": "cpu",
            "pin_memory": True
        },
        "offload_optimizer": {
            "device": "cpu",
            "pin_memory": True
        },
    }
}
```

### 混合精度训练
```python
# 混合精度配置
training_args = SFTArguments(
    fp16=True,  # 启用FP16
    bf16=True,  # 启用BF16 (推荐)
    dataloader_num_workers=4,
    save_safetensors=True,
)
```

### 长序列优化

**Ulysses序列并行**
```python
from swift.trainers import UlyssesTrainer

# 长序列并行处理
trainer = UlyssesTrainer(
    model=model,
    sequence_parallel_size=4,  # 分割成4块
    ring_attention=True,
)
```

## 特殊训练场景

### 多轮对话训练
```python
# 多轮对话数据处理
def preprocess_multi_turn(examples):
    conversations = []
    for example in examples:
        # 构建多轮对话格式
        conv = [
            {"role": "user", "content": example["question"]},
            {"role": "assistant", "content": example["answer"]},
            {"role": "user", "content": example["followup"]},
            {"role": "assistant", "content": example["response"]},
        ]
        conversations.append(conv)
    return conversations
```

### 多模态训练

**多模态SFT训练器**
```python
from swift.trainers import MultimodalSFTTrainer

# 多模态训练配置
trainer = MultimodalSFTTrainer(
    model=model,
    args=args,
    train_dataset=multimodal_data,
    image_processor=image_processor,
    tokenizer=tokenizer,
    image_aspect_ratio='pad',
)
```

### 提示学习
```python
# Prefix Tuning配置
from swift.tuners import PrefixTuningConfig

prefix_config = PrefixTuningConfig(
    num_virtual_tokens=20,
    prefix_projection=True,
    prefix_hidden_size=512,
)

trainer = SFTTrainer(
    model=model,
    peft_config=prefix_config,
)
```

## 训练监控和日志

### TensorBoard集成
```python
from swift.utils import TensorBoardCallback

# 添加TensorBoard回调
tensorboard_callback = TensorBoardCallback(
    logging_dir="./logs",
    logging_steps=10,
)

trainer.add_callback(tensorboard_callback)
```

### 自定义回调
```python
from swift.trainers import TrainerCallback

class CustomTrainingCallback(TrainerCallback):
    def on_train_begin(self, args, state, control, model=None, **kwargs):
        print("训练开始")

    def on_epoch_end(self, args, state, control, model=None, **kwargs):
        print(f"Epoch {state.epoch} 完成")

    def on_train_end(self, args, state, control, model=None, **kwargs):
        print("训练完成")

trainer.add_callback(CustomTrainingCallback())
```

## 训练最佳实践

### 学习率调度
```python
from transformers import get_linear_schedule_with_warmup

# 自定义学习率调度器
optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate)

num_training_steps = len(train_dataloader) * args.num_train_epochs
scheduler = get_linear_schedule_with_warmup(
    optimizer,
    num_warmup_steps=int(0.1 * num_training_steps),
    num_training_steps=num_training_steps,
)
```

### 数据优化
```python
# 高效的数据加载
from torch.utils.data import DataLoader

train_dataloader = DataLoader(
    train_dataset,
    batch_size=args.per_device_train_batch_size,
    shuffle=True,
    num_workers=4,  # 多进程数据加载
    pin_memory=True,  # 固定内存
    collate_fn=data_collator,
)
```

### 检查点管理
```python
# 定期保存检查点
training_args = SFTArguments(
    save_steps=500,  # 每500步保存
    save_total_limit=3,  # 最多保存3个检查点
    load_best_model_at_end=True,
    metric_for_best_model="eval_loss",
    greater_is_better=False,
)
```

## 错误处理和调试

### 常见训练错误

**OOM（内存不足）**
```python
# 解决方案
1. 减小batch_size
2. 启用梯度检查点
3. 使用CPU卸载
4. 启用FP16/BF16混合精度
5. 使用梯度累积
```

**NaN损失**
```python
# 检查和解决
def check_for_nan(loss):
    if torch.isnan(loss).any():
        print("Warning: NaN detected in loss")
        return torch.tensor(0.0, device=loss.device)
    return loss

# 在训练循环中检查
loss = compute_loss(model, batch)
loss = check_for_nan(loss)
```

### 训练稳定性

**梯度裁剪**
```python
training_args = SFTArguments(
    max_grad_norm=1.0,  # 梯度裁剪
)
```

**权重衰减**
```python
optimizer = torch.optim.AdamW(
    model.parameters(),
    lr=args.learning_rate,
    weight_decay=args.weight_decay,  # 权重衰减
)
```

## 性能基准测试

### 训练速度基准
```python
from swift.utils.benchmark import TrainingBenchmark

# 运行训练基准测试
benchmark = TrainingBenchmark(
    model_name_or_path='Qwen/Qwen2.5-7B-Instruct',
    dataset='alpaca',
    batch_size=2,
    sequence_length=2048,
)

results = benchmark.run()
print(f"训练速度: {results['tokens_per_second']} tokens/sec")
```

### 内存使用基准
```python
from swift.utils.benchmark import MemoryBenchmark

memory_benchmark = MemoryBenchmark()
memory_usage = memory_benchmark.measure_training(
    model=model,
    batch_size=2,
    sequence_length=2048,
)
print(f"GPU内存使用: {memory_usage['peak_gpu_memory']} GB")
```

---

*此指南专门针对Swift训练子系统的开发。对于其他模块，请参考相应的专门CLAUDE.md文件。*