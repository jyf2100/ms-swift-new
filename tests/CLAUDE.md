# Swift 测试指南

本文件为 Claude Code 在处理 Swift 测试代码时提供专门指导。

## 测试架构

### 目录结构
```
tests/
├── swift/                    # 核心框架测试
│   ├── trainers/             # 训练器测试
│   ├── llm/                  # LLM组件测试
│   ├── tuners/               # 微调方法测试
│   ├── cli/                  # CLI测试
│   └── utils/                # 工具函数测试
├── integration/              # 集成测试
├── performance/              # 性能测试
├── multimodal/              # 多模态测试
├── examples/                 # 示例测试
├── fixtures/                 # 测试数据
├── utils/                    # 测试工具
└── conftest.py              # pytest配置
```

### 测试框架配置

**pytest配置** (`tests/conftest.py`)
```python
import pytest
import torch
import tempfile
import shutil
from pathlib import Path

from swift import SwiftModel, get_template
from swift.tuners import LoraConfig, get_peft_model
from swift.trainers import SFTArguments, SFTTrainer
from swift.llm.model import get_default_template_type

@pytest.fixture(scope="session")
def device():
    """获取测试设备"""
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")

@pytest.fixture(scope="session")
def small_model():
    """小模型测试fixture"""
    return "Qwen/Qwen2.5-1.5B-Instruct"  # 使用1.5B模型进行测试

@pytest.fixture
def temp_dir():
    """临时目录fixture"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)

@pytest.fixture
def sample_dataset(temp_dir):
    """示例数据集fixture"""
    data = [
        {"instruction": "介绍一下Python", "output": "Python是一种高级编程语言..."},
        {"instruction": "什么是机器学习？", "output": "机器学习是AI的一个分支..."},
    ]

    dataset_path = Path(temp_dir) / "sample_dataset.json"
    import json
    with open(dataset_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return str(dataset_path)

@pytest.fixture
def lora_config():
    """LoRA配置fixture"""
    return LoraConfig(
        target_modules=["q_proj", "v_proj"],
        r=8,
        lora_alpha=16,
        lora_dropout=0.1,
    )

@pytest.fixture
def sft_args(temp_dir, small_model, sample_dataset):
    """SFT训练参数fixture"""
    return SFTArguments(
        model_name_or_path=small_model,
        dataset=sample_dataset,
        train_type="lora",
        output_dir=temp_dir,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=4,
        num_train_epochs=1,
        max_length=512,
        logging_steps=1,
        save_steps=10,
        save_total_limit=1,
        fp16=torch.cuda.is_available(),
        dataloader_num_workers=1,
        report_to="none",  # 不记录到任何日志系统
        seed=42,
    )
```

## 训练器测试

### SFT训练器测试

**SFTTrainer单元测试** (`tests/swift/trainers/test_sft_trainer.py`)
```python
import pytest
import torch
from unittest.mock import Mock, patch

from swift.trainers import SFTTrainer, SFTArguments
from swift.llm.dataset import load_dataset
from swift.llm.template import get_template

class TestSFTTrainer:
    """SFT训练器测试类"""

    def test_trainer_initialization(self, small_model, sft_args, sample_dataset):
        """测试训练器初始化"""
        # 加载数据和模型
        train_data = load_dataset('json', data_files=sample_dataset)
        model = SwiftModel.from_pretrained(small_model)
        tokenizer = model.tokenizer

        # 创建训练器
        trainer = SFTTrainer(
            model=model,
            args=sft_args,
            train_dataset=train_data,
            tokenizer=tokenizer,
        )

        # 验证初始化
        assert trainer.model is not None
        assert trainer.args is not None
        assert trainer.train_dataset is not None
        assert trainer.tokenizer is not None
        assert isinstance(trainer.args, SFTArguments)

    def test_train_step(self, trainer):
        """测试训练步骤"""
        # 创建训练批次
        batch = {
            'input_ids': torch.tensor([[1, 2, 3, 4, 5]]),
            'attention_mask': torch.tensor([[1, 1, 1, 1, 1]]),
            'labels': torch.tensor([[1, 2, 3, 4, 5]]),
        }

        # 执行训练步骤
        loss = trainer.train_step(batch)

        # 验证损失
        assert isinstance(loss, torch.Tensor)
        assert loss.dim() == 0  # 标量损失
        assert loss.item() >= 0  # 损失应该非负

    def test_evaluate(self, trainer):
        """测试评估功能"""
        # 创建评估数据
        eval_data = trainer.train_data[:1]  # 使用第一条数据作为评估数据

        # 执行评估
        eval_results = trainer.evaluate(eval_dataset=eval_data)

        # 验证评估结果
        assert isinstance(eval_results, dict)
        assert 'eval_loss' in eval_results
        assert eval_results['eval_loss'] >= 0

    def test_save_and_load_checkpoint(self, trainer, temp_dir):
        """测试检查点保存和加载"""
        checkpoint_dir = Path(temp_dir) / "checkpoint"

        # 保存检查点
        trainer.save_checkpoint(str(checkpoint_dir))

        # 验证文件存在
        assert checkpoint_dir.exists()
        assert (checkpoint_dir / "pytorch_model.bin").exists()
        assert (checkpoint_dir / "training_args.bin").exists()

        # 创建新训练器并加载检查点
        new_trainer = SFTTrainer(
            model=trainer.model,
            args=trainer.args,
            train_dataset=trainer.train_dataset,
            tokenizer=trainer.tokenizer,
        )

        new_trainer.load_checkpoint(str(checkpoint_dir))

        # 验证加载成功
        assert new_trainer.state.global_step == trainer.state.global_step

    @pytest.mark.parametrize("train_type", ["lora", "full", "qlora"])
    def test_different_training_types(self, small_model, sample_dataset, train_type):
        """测试不同训练类型"""
        args = SFTArguments(
            model_name_or_path=small_model,
            dataset=sample_dataset,
            train_type=train_type,
            output_dir=temp_dir,
            per_device_train_batch_size=1,
            num_train_epochs=1,
            max_length=512,
            fp16=torch.cuda.is_available(),
        )

        # 根据训练类型设置配置
        if train_type == "lora":
            from swift.tuners import LoraConfig
            args.lora_config = LoraConfig(r=8, lora_alpha=16)
        elif train_type == "qlora":
            from swift.tuners import LoraConfig
            args.lora_config = LoraConfig(
                r=8,
                lora_alpha=16,
                load_in_4bit=True,
            )

        # 创建训练器
        train_data = load_dataset('json', data_files=sample_dataset)
        model = SwiftModel.from_pretrained(small_model, args)
        trainer = SFTTrainer(
            model=model,
            args=args,
            train_dataset=train_data,
            tokenizer=model.tokenizer,
        )

        # 验证训练器配置
        assert trainer.args.train_type == train_type

        if train_type in ["lora", "qlora"]:
            assert hasattr(trainer.model, 'peft_config')

    def test_gradient_accumulation(self, trainer):
        """测试梯度累积"""
        original_batch_size = trainer.args.per_device_train_batch_size
        original_grad_steps = trainer.args.gradient_accumulation_steps

        # 设置梯度累积
        trainer.args.per_device_train_batch_size = 1
        trainer.args.gradient_accumulation_steps = 4

        # 验证有效批次大小
        effective_batch_size = (
            trainer.args.per_device_train_batch_size *
            trainer.args.gradient_accumulation_steps
        )
        assert effective_batch_size == 4

        # 恢复原始设置
        trainer.args.per_device_train_batch_size = original_batch_size
        trainer.args.gradient_accumulation_steps = original_grad_steps

    @patch('torch.cuda.is_available')
    def test_mixed_precision_training(self, mock_cuda, trainer):
        """测试混合精度训练"""
        mock_cuda.return_value = True

        # 启用混合精度
        trainer.args.fp16 = True

        # 验证配置
        assert trainer.args.fp16 is True

        # 验证模型支持混合精度
        if hasattr(trainer.model, 'gradient_checkpointing_enable'):
            trainer.model.gradient_checkpointing_enable()
            assert trainer.model.is_gradient_checkpointing is True

class TestSFTTrainerIntegration:
    """SFT训练器集成测试"""

    def test_end_to_end_training(self, small_model, sample_dataset, temp_dir):
        """端到端训练测试"""
        # 设置训练参数
        args = SFTArguments(
            model_name_or_path=small_model,
            dataset=sample_dataset,
            train_type="lora",
            output_dir=temp_dir,
            per_device_train_batch_size=1,
            gradient_accumulation_steps=2,
            num_train_epochs=1,
            max_length=256,
            logging_steps=1,
            save_steps=5,
            save_total_limit=1,
            fp16=torch.cuda.is_available(),
            dataloader_num_workers=1,
            report_to="none",
            seed=42,
        )

        # 加载数据和模型
        train_data = load_dataset('json', data_files=sample_dataset)
        model = SwiftModel.from_pretrained(small_model, args)
        tokenizer = model.tokenizer

        # 创建并训练
        trainer = SFTTrainer(
            model=model,
            args=args,
            train_dataset=train_data,
            tokenizer=tokenizer,
        )

        # 执行训练
        trainer.train()

        # 验证训练完成
        assert trainer.state.global_step > 0
        assert trainer.state.trial_name is None  # 训练完成

        # 验证模型保存
        output_dir = Path(args.output_dir)
        assert output_dir.exists()
        assert (output_dir / "adapter_model.bin").exists()
```

### RLHF训练器测试

**RLHFTrainer测试** (`tests/swift/trainers/test_rlhf_trainer.py`)
```python
import pytest
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from swift.trainers import RLHFTrainer, RLHFArguments
from swift.llm.dataset import load_preference_dataset

class TestRLHFTrainer:
    """RLHF训练器测试类"""

    def test_dpo_trainer_initialization(self, small_model, lora_config):
        """测试DPO训练器初始化"""
        # 创建偏好数据集
        preference_data = [
            {
                "prompt": "介绍一下Python",
                "chosen": "Python是一种高级编程语言...",
                "rejected": "Python是一个简单的语言...",
            }
        ]

        # 设置DPO参数
        args = RLHFArguments(
            model_name_or_path=small_model,
            dataset="preference_data",  # 这里应该是注册的数据集名称
            rlhf_type="dpo",
            train_type="lora",
            beta=0.1,
            learning_rate=1e-6,
            per_device_train_batch_size=1,
            gradient_accumulation_steps=4,
            num_train_epochs=1,
            max_length=512,
        )

        # 加载模型
        model = AutoModelForCausalLM.from_pretrained(small_model)
        ref_model = AutoModelForCausalLM.from_pretrained(small_model)
        tokenizer = AutoTokenizer.from_pretrained(small_model)

        # 创建训练器
        trainer = RLHFTrainer(
            model=model,
            ref_model=ref_model,
            args=args,
            train_dataset=preference_data,
            tokenizer=tokenizer,
        )

        # 验证初始化
        assert trainer.model is not None
        assert trainer.ref_model is not None
        assert trainer.args.rlhf_type == "dpo"
        assert trainer.args.beta == 0.1

    def test_dpo_loss_computation(self, trainer):
        """测试DPO损失计算"""
        # 创建偏好批次
        batch = {
            'prompt_input_ids': torch.tensor([[1, 2, 3]]),
            'prompt_attention_mask': torch.tensor([[1, 1, 1]]),
            'chosen_input_ids': torch.tensor([[1, 2, 3, 4, 5]]),
            'chosen_attention_mask': torch.tensor([[1, 1, 1, 1, 1]]),
            'rejected_input_ids': torch.tensor([[1, 2, 3, 6, 7]]),
            'rejected_attention_mask': torch.tensor([[1, 1, 1, 1, 1]]),
        }

        # 计算DPO损失
        loss = trainer.compute_loss(batch)

        # 验证损失
        assert isinstance(loss, torch.Tensor)
        assert loss.dim() == 0
        assert loss.item() >= 0

    @pytest.mark.parametrize("rlhf_type", ["dpo", "ppo", "grpo", "kto"])
    def test_different_rlhf_types(self, small_model, rlhf_type):
        """测试不同RLHF算法"""
        args = RLHFArguments(
            model_name_or_path=small_model,
            dataset="preference_dataset",
            rlhf_type=rlhf_type,
            train_type="lora",
            learning_rate=1e-6,
            per_device_train_batch_size=1,
            num_train_epochs=1,
        )

        # 根据算法类型设置特定参数
        if rlhf_type == "dpo":
            args.beta = 0.1
        elif rlhf_type == "ppo":
            args.ppo_eps = 0.2
            args.ppo_epochs = 4
        elif rlhf_type == "grpo":
            args.grpo_alpha = 1.0
            args.grpo_beta = 0.1
        elif rlhf_type == "kto":
            args.kto_beta = 0.1
            args.kto_desirable_loss_weight = 1.0

        # 验证配置
        assert args.rlhf_type == rlhf_type

class TestRLHFTrainerIntegration:
    """RLHF训练器集成测试"""

    def test_dpo_training_workflow(self, small_model, temp_dir):
        """DPO训练工作流测试"""
        # 创建偏好数据
        preference_data = [
            {
                "prompt": "什么是机器学习？",
                "chosen": "机器学习是人工智能的一个分支...",
                "rejected": "机器学习就是让机器学习...",
            },
            {
                "prompt": "请解释深度学习",
                "chosen": "深度学习是机器学习的一个子领域...",
                "rejected": "深度学习就是用神经网络学习...",
            }
        ]

        # 保存数据
        import json
        data_path = Path(temp_dir) / "preference_data.json"
        with open(data_path, 'w', encoding='utf-8') as f:
            json.dump(preference_data, f, ensure_ascii=False, indent=2)

        # 设置训练参数
        args = RLHFArguments(
            model_name_or_path=small_model,
            dataset=str(data_path),
            rlhf_type="dpo",
            train_type="lora",
            beta=0.1,
            learning_rate=1e-6,
            per_device_train_batch_size=1,
            gradient_accumulation_steps=2,
            num_train_epochs=1,
            max_length=256,
            output_dir=temp_dir,
            logging_steps=1,
            save_steps=2,
            save_total_limit=1,
            fp16=torch.cuda.is_available(),
            report_to="none",
        )

        # 加载模型
        model = AutoModelForCausalLM.from_pretrained(small_model)
        ref_model = AutoModelForCausalLM.from_pretrained(small_model)
        tokenizer = AutoTokenizer.from_pretrained(small_model)

        # 创建并训练
        trainer = RLHFTrainer(
            model=model,
            ref_model=ref_model,
            args=args,
            train_dataset=preference_data,
            tokenizer=tokenizer,
        )

        # 执行训练
        trainer.train()

        # 验证训练完成
        assert trainer.state.global_step > 0
        assert trainer.state.trial_name is None

        # 验证模型保存
        output_dir = Path(args.output_dir)
        assert output_dir.exists()
        assert (output_dir / "adapter_model.bin").exists()
```

## LLM组件测试

### 模型注册测试

**模型注册测试** (`tests/swift/llm/test_model_registry.py`)
```python
import pytest
from swift.llm.model import (
    get_model_info,
    register_model,
    get_default_template_type,
    SUPPORTED_MODELS,
)

class TestModelRegistry:
    """模型注册系统测试"""

    def test_get_model_info(self, small_model):
        """测试获取模型信息"""
        model_info = get_model_info(small_model)

        assert model_info is not None
        assert 'model_type' in model_info
        assert 'template' in model_info
        assert 'support_flash_attn' in model_info

    def test_get_default_template_type(self, small_model):
        """测试获取默认模板类型"""
        template_type = get_default_template_type(small_model)

        assert template_type is not None
        assert isinstance(template_type, str)

    def test_supported_models_coverage(self):
        """测试支持的模型覆盖"""
        assert len(SUPPORTED_MODELS) > 0

        # 验证关键模型类型
        key_models = ['qwen', 'llama', 'baichuan', 'internlm']
        for model_type in key_models:
            assert any(model_type in model_key for model_key in SUPPORTED_MODELS)

    def test_custom_model_registration(self):
        """测试自定义模型注册"""
        @register_model('test_model')
        class TestModel:
            model_type = 'test'
            template = 'test_template'
            support_flash_attn = False

        # 验证注册成功
        assert 'test_model' in SUPPORTED_MODELS
        assert SUPPORTED_MODELS['test_model'].model_type == 'test'

    @pytest.mark.parametrize("model_family", [
        "qwen2.5", "llama3.1", "baichuan2", "internlm3"
    ])
    def test_model_families(self, model_family):
        """测试模型族支持"""
        # 查找该族的具体模型
        family_models = [
            model_key for model_key in SUPPORTED_MODELS.keys()
            if model_family in model_key.lower()
        ]

        assert len(family_models) > 0, f"未找到 {model_family} 模型族"

        # 验证模型信息完整性
        for model_key in family_models:
            model_info = SUPPORTED_MODELS[model_key]
            assert hasattr(model_info, 'model_type')
            assert hasattr(model_info, 'template')
```

### 模板系统测试

**模板系统测试** (`tests/swift/llm/test_template.py`)
```python
import pytest
from swift.llm.template import get_template, SUPPORTED_TEMPLATES

class TestChatTemplate:
    """聊天模板测试类"""

    def test_qwen_template(self):
        """测试Qwen模板"""
        from transformers import AutoTokenizer

        # 使用一个小的tokenizer进行测试
        tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct")
        template = get_template('qwen', tokenizer)

        # 测试单轮对话
        conversations = [
            {"role": "user", "content": "你好"},
            {"role": "assistant", "content": "你好！有什么可以帮助你的吗？"},
        ]

        input_ids = template.encode_conversations(conversations)
        assert isinstance(input_ids, list)
        assert len(input_ids) > 0

        # 测试解码
        response_start = template.get_response_start_tokens()
        assert isinstance(response_start, list)

    def test_multimodal_template(self):
        """测试多模态模板"""
        from swift.llm.template import VisionLanguageTemplate
        from transformers import AutoImageProcessor, AutoTokenizer

        # 创建测试的多模态模板
        tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen2-VL-1.5B-Instruct")
        image_processor = AutoImageProcessor.from_pretrained("Qwen/Qwen2-VL-1.5B-Instruct")
        template = VisionLanguageTemplate(tokenizer, image_processor)

        # 测试多模态对话
        conversations = [
            {
                "role": "user",
                "content": {
                    "images": ["test_image.jpg"],
                    "text": "描述这张图片"
                }
            },
            {
                "role": "assistant",
                "content": "这是一张测试图片的描述。"
            }
        ]

        # 注意：这里需要实际的图像数据，在测试中使用mock数据
        with pytest.raises(Exception):  # 预期会失败，因为没有实际图像
            input_ids = template.encode_conversations(conversations)

    def test_template_system_completeness(self):
        """测试模板系统完整性"""
        assert len(SUPPORTED_TEMPLATES) > 0

        # 验证关键模板类型
        key_templates = ['qwen', 'llama', 'baichuan']
        for template_type in key_templates:
            assert template_type in SUPPORTED_TEMPLATES

    @pytest.mark.parametrize("template_type", ["qwen", "llama"])
    def test_template_encoding_consistency(self, template_type):
        """测试模板编码一致性"""
        from transformers import AutoTokenizer

        # 获取模型名称
        model_map = {
            'qwen': "Qwen/Qwen2.5-1.5B-Instruct",
            'llama': "meta-llama/Llama-3.1-8B-Instruct",
        }

        if template_type not in model_map:
            pytest.skip(f"跳过 {template_type} 模板测试")

        # 创建tokenizer和模板
        tokenizer = AutoTokenizer.from_pretrained(model_map[template_type])
        template = get_template(template_type, tokenizer)

        # 相同对话应该产生相同的编码
        conversations = [
            {"role": "user", "content": "测试消息"},
            {"role": "assistant", "content": "测试回复"},
        ]

        input_ids1 = template.encode_conversations(conversations)
        input_ids2 = template.encode_conversations(conversations)

        assert input_ids1 == input_ids2
```

## 集成测试

### 端到端训练测试

**完整训练流水线测试** (`tests/integration/test_training_pipeline.py`)
```python
import pytest
import torch
import tempfile
import shutil
from pathlib import Path

from swift import SwiftModel
from swift.trainers import SFTTrainer, SFTArguments
from swift.llm.dataset import load_dataset
from swift.llm.template import get_template

class TestTrainingPipeline:
    """训练流水线集成测试"""

    @pytest.mark.slow
    def test_lora_training_pipeline(self, small_model):
        """LoRA训练流水线测试"""
        with tempfile.TemporaryDirectory() as temp_dir:
            # 创建测试数据
            train_data = [
                {"instruction": "介绍Python", "output": "Python是一种编程语言..."},
                {"instruction": "什么是AI？", "output": "AI是人工智能..."},
            ]

            data_path = Path(temp_dir) / "train_data.json"
            import json
            with open(data_path, 'w', encoding='utf-8') as f:
                json.dump(train_data, f, ensure_ascii=False, indent=2)

            # 设置训练参数
            args = SFTArguments(
                model_name_or_path=small_model,
                dataset=str(data_path),
                train_type="lora",
                output_dir=temp_dir,
                per_device_train_batch_size=1,
                gradient_accumulation_steps=4,
                num_train_epochs=1,
                max_length=256,
                logging_steps=1,
                save_steps=10,
                save_total_limit=1,
                fp16=torch.cuda.is_available(),
                dataloader_num_workers=1,
                report_to="none",
                seed=42,
                lora_rank=8,
                lora_alpha=16,
            )

            # 执行训练流水线
            self._run_training_pipeline(args)

            # 验证输出
            self._verify_training_output(temp_dir)

    def _run_training_pipeline(self, args):
        """运行训练流水线"""
        # 加载数据
        train_data = load_dataset('json', data_files=args.dataset)

        # 加载模型
        model = SwiftModel.from_pretrained(args.model_name_or_path, args)
        tokenizer = model.tokenizer

        # 创建训练器
        trainer = SFTTrainer(
            model=model,
            args=args,
            train_dataset=train_data,
            tokenizer=tokenizer,
        )

        # 执行训练
        trainer.train()

        return trainer

    def _verify_training_output(self, output_dir):
        """验证训练输出"""
        output_path = Path(output_dir)

        # 验证关键文件
        assert output_path.exists()
        assert (output_path / "adapter_model.bin").exists()
        assert (output_path / "training_args.bin").exists()
        assert (output_path / "adapter_config.json").exists()

        # 验证日志文件
        log_files = list(output_path.glob("*.log"))
        assert len(log_files) > 0

    @pytest.mark.slow
    def test_model_export_pipeline(self, small_model):
        """模型导出流水线测试"""
        with tempfile.TemporaryDirectory() as temp_dir:
            # 先进行LoRA训练
            lora_output = Path(temp_dir) / "lora_output"
            args = SFTArguments(
                model_name_or_path=small_model,
                dataset="test_dataset",  # 需要实际的数据集
                train_type="lora",
                output_dir=str(lora_output),
                per_device_train_batch_size=1,
                num_train_epochs=1,
                max_length=256,
                fp16=torch.cuda.is_available(),
                lora_rank=8,
                lora_alpha=16,
            )

            # 训练LoRA模型
            trainer = self._run_training_pipeline(args)

            # 导出模型
            from swift.cli.export import export_main

            export_output = Path(temp_dir) / "exported_model"
            export_args = [
                "--model", small_model,
                "--adapter", str(lora_output),
                "--output_dir", str(export_output),
                "--quant_method", "awq",
            ]

            export_main(export_args)

            # 验证导出结果
            assert export_output.exists()
            assert (export_output / "config.json").exists()
```

## 性能测试

### 推理性能测试

**推理性能基准测试** (`tests/performance/test_inference_performance.py`)
```python
import pytest
import time
import torch
from swift.llm import infer_main
from swift.llm.infer import get_vllm_engine

class TestInferencePerformance:
    """推理性能测试"""

    @pytest.mark.performance
    def test_vllm_throughput(self, small_model):
        """测试vLLM推理吞吐量"""
        prompts = [
            "请介绍一下人工智能的发展历史",
            "解释一下深度学习的基本原理",
            "如何优化机器学习模型的性能？",
            "什么是自然语言处理？",
            "介绍一下计算机视觉的应用",
        ] * 10  # 重复测试

        # 加载vLLM引擎
        engine = get_vllm_engine(
            small_model,
            tensor_parallel_size=1,
            max_num_batched_tokens=4096,
        )

        # 预热
        engine.generate(["测试"], max_tokens=10)

        # 性能测试
        start_time = time.time()
        results = engine.generate(prompts, max_tokens=100)
        end_time = time.time()

        # 计算性能指标
        total_time = end_time - start_time
        total_tokens = sum(len(output.outputs[0].token_ids) for output in results)
        tokens_per_second = total_tokens / total_time

        # 性能断言（根据实际硬件调整）
        assert tokens_per_second > 10  # 至少10 tokens/s
        assert total_time < 60  # 总时间不超过60秒

        print(f"vLLM推理性能: {tokens_per_second:.2f} tokens/s")
        print(f"总时间: {total_time:.2f}s")
        print(f"总token数: {total_tokens}")

    @pytest.mark.performance
    def test_memory_usage(self, small_model):
        """测试内存使用情况"""
        import psutil
        import os

        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024**3  # GB

        # 加载模型
        engine = get_vllm_engine(
            small_model,
            tensor_parallel_size=1,
        )

        loaded_memory = process.memory_info().rss / 1024**3

        # 推理测试
        prompts = ["测试推理性能"] * 5
        engine.generate(prompts, max_tokens=50)

        inference_memory = process.memory_info().rss / 1024**3

        # 内存使用分析
        model_memory = loaded_memory - initial_memory
        inference_overhead = inference_memory - loaded_memory

        print(f"初始内存: {initial_memory:.2f} GB")
        print(f"加载模型后: {loaded_memory:.2f} GB")
        print(f"模型内存: {model_memory:.2f} GB")
        print(f"推理开销: {inference_overhead:.2f} GB")

        # 内存使用断言
        assert model_memory < 10  # 模型内存应小于10GB
        assert inference_overhead < 2  # 推理开销应小于2GB

    @pytest.mark.performance
    @pytest.mark.parametrize("batch_size", [1, 4, 8])
    def test_batch_scaling(self, small_model, batch_size):
        """测试批处理扩展性"""
        prompts = [
            "请介绍一下Python编程语言的特点",
            "解释机器学习中的过拟合现象",
            "如何提高深度学习模型的训练效率？",
            "什么是大语言模型？",
        ] * batch_size

        engine = get_vllm_engine(
            small_model,
            max_num_batched_tokens=2048,
        )

        # 测试不同批处理大小
        start_time = time.time()
        results = engine.generate(prompts, max_tokens=50)
        end_time = time.time()

        total_time = end_time - start_time
        avg_time_per_request = total_time / len(prompts)

        # 计算效率指标
        total_input_tokens = sum(len(output.prompt_token_ids) for output in results)
        total_output_tokens = sum(len(output.outputs[0].token_ids) for output in results)
        tokens_per_second = (total_input_tokens + total_output_tokens) / total_time

        print(f"批大小: {batch_size}")
        print(f"总时间: {total_time:.2f}s")
        print(f"平均每请求时间: {avg_time_per_request:.3f}s")
        print(f"推理速度: {tokens_per_second:.2f} tokens/s")

        # 验证批处理效率
        assert avg_time_per_request < 30  # 平均每请求不超过30秒
        assert tokens_per_second > 5  # 推理速度合理

class TestTrainingPerformance:
    """训练性能测试"""

    @pytest.mark.performance
    def test_training_throughput(self, small_model, sample_dataset):
        """测试训练吞吐量"""
        args = SFTArguments(
            model_name_or_path=small_model,
            dataset=sample_dataset,
            train_type="lora",
            output_dir=tempfile.mkdtemp(),
            per_device_train_batch_size=2,
            gradient_accumulation_steps=4,
            num_train_epochs=1,
            max_length=512,
            logging_steps=1,
            save_steps=50,
            save_total_limit=1,
            fp16=torch.cuda.is_available(),
            dataloader_num_workers=2,
            report_to="none",
            seed=42,
            lora_rank=8,
            lora_alpha=16,
        )

        # 加载数据和模型
        train_data = load_dataset('json', data_files=sample_dataset)
        model = SwiftModel.from_pretrained(args.model_name_or_path, args)
        tokenizer = model.tokenizer

        # 创建训练器
        trainer = SFTTrainer(
            model=model,
            args=args,
            train_dataset=train_data,
            tokenizer=tokenizer,
        )

        # 性能监控
        start_time = time.time()
        trainer.train()
        end_time = time.time()

        # 计算性能指标
        training_time = end_time - start_time
        steps_per_second = trainer.state.global_step / training_time
        total_samples = len(train_data) * args.num_train_epochs
        samples_per_second = total_samples / training_time

        print(f"训练时间: {training_time:.2f}s")
        print(f"训练步数: {trainer.state.global_step}")
        print(f"步数/秒: {steps_per_second:.2f}")
        print(f"样本/秒: {samples_per_second:.2f}")

        # 性能断言
        assert steps_per_second > 0.1  # 至少每秒0.1步
        assert samples_per_second > 0.5  # 至少每秒0.5个样本
```

## 测试工具

### 测试数据生成

**测试数据生成器** (`tests/utils/data_generator.py`)
```python
import json
import random
from typing import List, Dict, Any

class TestDataGenerator:
    """测试数据生成器"""

    @staticmethod
    def generate_sft_dataset(num_samples: int = 100) -> List[Dict[str, str]]:
        """生成SFT训练数据"""
        instructions = [
            "请介绍一下{topic}",
            "解释一下{concept}的基本原理",
            "如何优化{process}？",
            "什么是{term}？",
            "请说明{procedure}的步骤",
        ]

        topics = [
            "Python编程", "机器学习", "深度学习", "自然语言处理",
            "计算机视觉", "数据分析", "人工智能", "算法设计",
        ]

        outputs = [
            "{topic}是一种重要的技术领域...",
            "从技术角度来看，{concept}的核心原理是...",
            "优化{process}的主要方法包括...",
            "{term}在计算机科学中定义为...",
            "执行{procedure}的具体步骤如下...",
        ]

        dataset = []
        for i in range(num_samples):
            instruction = random.choice(instructions).format(
                topic=random.choice(topics),
                concept=random.choice(topics),
                process=random.choice(topics),
                term=random.choice(topics),
                procedure=random.choice(topics),
            )

            output = random.choice(outputs).format(
                topic=random.choice(topics),
                concept=random.choice(topics),
                process=random.choice(topics),
                term=random.choice(topics),
                procedure=random.choice(topics),
            )

            dataset.append({
                "instruction": instruction,
                "input": "",
                "output": output,
            })

        return dataset

    @staticmethod
    def generate_preference_dataset(num_samples: int = 50) -> List[Dict[str, str]]:
        """生成偏好数据集"""
        prompts = [
            "请解释人工智能的基本概念",
            "如何学习机器学习？",
            "Python适合用来做什么？",
            "深度学习有哪些应用？",
            "如何提高编程技能？",
        ]

        dataset = []
        for i in range(num_samples):
            prompt = random.choice(prompts)

            # 生成偏好和拒绝回答
            chosen = f"关于{prompt}，详细的专业解答是..."
            rejected = f"{prompt}的简单回答是..."

            dataset.append({
                "prompt": prompt,
                "chosen": chosen,
                "rejected": rejected,
            })

        return dataset

    @staticmethod
    def generate_multimodal_dataset(num_samples: int = 30) -> List[Dict[str, Any]]:
        """生成多模态数据集"""
        image_descriptions = [
            "一张显示城市夜景的图片",
            "一个绿色的自然景观",
            "一群人在会议室讨论",
            "一本打开的技术书籍",
            "一个复杂的流程图",
        ]

        questions = [
            "这张图片展示了什么内容？",
            "请描述图片中的主要元素",
            "图片中的场景发生在哪里？",
            "这个图表说明了什么问题？",
            "你能分析图片的技术细节吗？",
        ]

        answers = [
            "图片展示了详细的场景信息...",
            "从技术角度来看，这个图像描述了...",
            "图片中的主要元素包括...",
            "根据图像内容，我们可以得出...",
        ]

        dataset = []
        for i in range(num_samples):
            description = random.choice(image_descriptions)
            question = random.choice(questions)
            answer = random.choice(answers)

            dataset.append({
                "image": f"test_image_{i}.jpg",
                "conversations": [
                    {
                        "from": "human",
                        "value": f"<image>\n\n{question}"
                    },
                    {
                        "from": "gpt",
                        "value": answer
                    }
                ]
            })

        return dataset

    @staticmethod
    def save_dataset(dataset: List[Dict], file_path: str, format: str = "json"):
        """保存数据集"""
        if format == "json":
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(dataset, f, ensure_ascii=False, indent=2)
        elif format == "jsonl":
            with open(file_path, 'w', encoding='utf-8') as f:
                for item in dataset:
                    f.write(json.dumps(item, ensure_ascii=False) + '\n')
        else:
            raise ValueError(f"Unsupported format: {format}")

# 使用示例
if __name__ == "__main__":
    # 生成测试数据
    sft_data = TestDataGenerator.generate_sft_dataset(10)
    TestDataGenerator.save_dataset(sft_data, "test_sft_data.json")

    preference_data = TestDataGenerator.generate_preference_dataset(5)
    TestDataGenerator.save_dataset(preference_data, "test_preference_data.jsonl", "jsonl")

    multimodal_data = TestDataGenerator.generate_multimodal_dataset(3)
    TestDataGenerator.save_dataset(multimodal_data, "test_multimodal_data.json")
```

### 性能监控工具

**性能监控器** (`tests/utils/performance_monitor.py`)
```python
import time
import torch
import psutil
import threading
from typing import Dict, List, Optional
from dataclasses import dataclass
from contextlib import contextmanager

@dataclass
class PerformanceMetrics:
    """性能指标数据类"""
    cpu_usage: float
    memory_usage: float
    gpu_memory: Optional[float]
    execution_time: float
    tokens_processed: Optional[int]
    throughput: Optional[float]

class PerformanceMonitor:
    """性能监控器"""

    def __init__(self, monitor_interval: float = 0.5):
        self.monitor_interval = monitor_interval
        self.monitoring = False
        self.metrics: List[PerformanceMetrics] = []
        self.start_time: Optional[float] = None
        self.tokens_processed: int = 0

    def start_monitoring(self):
        """开始监控"""
        self.monitoring = True
        self.start_time = time.time()
        self.metrics = []

        # 启动后台监控线程
        self.monitor_thread = threading.Thread(target=self._monitor_loop)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()

    def stop_monitoring(self) -> Dict[str, float]:
        """停止监控并返回结果"""
        self.monitoring = False
        if hasattr(self, 'monitor_thread'):
            self.monitor_thread.join()

        if self.metrics:
            avg_cpu = sum(m.cpu_usage for m in self.metrics) / len(self.metrics)
            avg_memory = sum(m.memory_usage for m in self.metrics) / len(self.metrics)
            avg_gpu_memory = None
            if any(m.gpu_memory for m in self.metrics):
                gpu_memories = [m.gpu_memory for m in self.metrics if m.gpu_memory]
                avg_gpu_memory = sum(gpu_memories) / len(gpu_memories)

            execution_time = time.time() - self.start_time if self.start_time else 0

            return {
                'avg_cpu_usage': avg_cpu,
                'avg_memory_usage': avg_memory,
                'avg_gpu_memory': avg_gpu_memory,
                'execution_time': execution_time,
                'tokens_processed': self.tokens_processed,
                'throughput': self.tokens_processed / execution_time if execution_time > 0 else 0,
            }
        else:
            return {}

    def _monitor_loop(self):
        """监控循环"""
        process = psutil.Process()
        while self.monitoring:
            # CPU和内存使用
            cpu_usage = process.cpu_percent()
            memory_usage = process.memory_info().rss / 1024**3  # GB

            # GPU内存使用
            gpu_memory = None
            if torch.cuda.is_available():
                gpu_memory = torch.cuda.memory_allocated() / 1024**3  # GB

            # 创建指标
            metrics = PerformanceMetrics(
                cpu_usage=cpu_usage,
                memory_usage=memory_usage,
                gpu_memory=gpu_memory,
                execution_time=time.time() - self.start_time if self.start_time else 0,
                tokens_processed=None,
                throughput=None,
            )

            self.metrics.append(metrics)
            time.sleep(self.monitor_interval)

    def add_tokens(self, num_tokens: int):
        """添加处理的token数"""
        self.tokens_processed += num_tokens

@contextmanager
def performance_context():
    """性能监控上下文管理器"""
    monitor = PerformanceMonitor()
    monitor.start_monitoring()
    try:
        yield monitor
    finally:
        results = monitor.stop_monitoring()
        print("性能监控结果:")
        for key, value in results.items():
            if value is not None:
                if isinstance(value, float):
                    print(f"  {key}: {value:.3f}")
                else:
                    print(f"  {key}: {value}")

# 使用示例
if __name__ == "__main__":
    with performance_context() as monitor:
        # 模拟一些计算
        time.sleep(2)
        monitor.add_tokens(1000)

        # 模拟GPU使用
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            dummy_tensor = torch.randn(1000, 1000).cuda()
            time.sleep(1)
```

---

*此指南专门针对Swift测试系统的开发。对于其他模块，请参考相应的专门CLAUDE.md文件。*