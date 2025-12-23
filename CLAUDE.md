# CLAUDE.md

本文件为 Claude Code 在处理 MS-SWIFT (Scalable lightWeight Infrastructure for Fine-Tuning) 项目时提供指导。

## 规则
- 所有交互都必须用中文
- 所有代码都必须用中文注释
- 所有文档使用中文

## 快速导航

- **核心框架指南** → [swift/CLAUDE.md](swift/CLAUDE.md)
- **训练子系统** → [swift/trainers/CLAUDE.md](swift/trainers/CLAUDE.md)
- **大语言模型组件** → [swift/llm/CLAUDE.md](swift/llm/CLAUDE.md)
- **使用示例** → [examples/CLAUDE.md](examples/CLAUDE.md)
- **测试指南** → [tests/CLAUDE.md](tests/CLAUDE.md)

## 项目概述

MS-SWIFT 是一个企业级AI框架，用于训练、微调和部署大语言模型（LLM）和多模态大模型。支持600+大语言模型和300+多模态模型的完整ML生命周期工具链。

### 核心能力

- **训练**: 预训练、SFT、RLHF（DPO、PPO、GRPO）、多模态训练
- **推理**: vLLM、SGLang、LMDeploy、PyTorch引擎，支持张量并行
- **模型支持**: Qwen、InternLM、GLM、Mistral、DeepSeek、Baichuan、Gemma、LLaMA等
- **优化**: LoRA、QLoRA、DoRA、GaLore、量化（AWQ、GPTQ、BNB）
- **部署**: OpenAI兼容API、Web界面、生产级服务
- **扩展**: Megatron并行、DeepSpeed、多GPU分布式训练

## 核心原则

1. **模型注册优先**: 新模型总是在 `swift/llm/model/` 中注册，提供正确的模板
2. **训练器抽象**: 使用基础训练器类确保不同训练类型的一致行为
3. **多引擎支持**: 在vLLM、SGLang、LMDeploy后端间保持兼容性
4. **性能优先**: 同时优化训练效率和推理速度
5. **可扩展架构**: 使用插件系统自定义组件（损失函数、指标、回调）
6. **全面测试**: 测试模型集成、训练流水线和推理端点

## 主要开发流程

### 模型集成流程
```bash
# 1. 在 swift/llm/model/ 中注册新模型
# 2. 定义模型配置和模板
# 3. 如需要，添加模型特定的预处理器
# 4. 使用 swift infer 命令测试注册
# 5. 使用 swift sft 命令添加训练支持
```

### 训练流程
```bash
# 单GPU训练
swift sft --model Qwen/Qwen2.5-7B-Instruct --dataset custom_data --train_type lora

# 多GPU分布式训练
NPROC_PER_NODE=4 swift sft --model model_path --dataset data --train_type lora

# 大模型Megatron并行训练
megatron sft --model large_model_path --megatron_config config.yaml
```

### RLHF训练流程
```bash
# DPO训练
swift rlhf --rlhf_type dpo --model model_path --dataset preference_data

# 使用自定义奖励模型的GRPO
swift rlhf --rlhf_type grpo --model model_path --dataset grpo_data --reward_model custom_rm
```

### 部署流程
```bash
# 训练 -> 导出 -> 部署
swift sft ...                                    # 训练
swift export --quant_method awq --output_dir quantized_model  # 量化
swift deploy --model quantized_model --infer_backend vllm   # 部署
```

## 技术栈

**核心框架**: Python 3.8-3.12, PyTorch ≥2.0
**机器学习库**: Transformers ≥4.33, PEFT ≥0.11, TRL ≥0.15, ModelScope ≥1.23
**训练**: DeepSpeed, Accelerate, Flash Attention, Liger-Kernel
**推理**: vLLM ≥0.5.1, SGLang ≥0.4.6, LMDeploy ≥0.5
**API**: FastAPI, Uvicorn, OpenAI兼容端点
**用户界面**: Gradio ≥3.40.0 Web界面
**数据处理**: Datasets ≥3.0, TensorBoard, OmegaConf
**硬件支持**: CPU, RTX系列, T4/V100, A10/A100/H100, 昇腾NPU, MPS

## 架构指南

### 目录结构
```
swift/                    # 核心框架
├── trainers/            # 训练基础设施（SFT、RLHF、DPO、GRPO）
├── llm/
│   ├── model/          # 600+ 模型注册和配置
│   ├── infer/          # 多引擎推理（vLLM、SGLang、LMDeploy）
│   ├── dataset/        # 150+ 数据集和预处理
│   └── template/       # 模型特定的对话模板
├── tuners/             # LoRA、QLoRA、DoRA、GaLore实现
├── cli/                # 统一命令行接口
├── megatron/           # 大规模并行训练
└── utils/              # 工具类和共享组件

examples/               # 使用示例和最佳实践
tests/                  # 全面测试套件
docs/                   # 多语言文档
requirements/           # 依赖配置
```

### 组件交互
1. **CLI层**: 统一入口点（`swift pt/sft/infer/deploy/eval/export/rlhf`）
2. **模型注册**: 动态模型加载和配置系统
3. **训练器抽象**: 跨训练类型的一致接口
4. **推理引擎**: 可插拔后端支持不同部署场景
5. **数据流水线**: 可扩展的数据预处理和加载

## 开发指南

### 代码风格标准
- 遵循PEP 8 Python代码规范，使用类型提示
- 所有公共函数和类使用文档字符串
- 包含全面的错误处理和适当的日志记录
- 保持模型配置的向后兼容性

### 测试要求
- `tests/` 中所有新组件的单元测试
- 模型注册和训练工作流的集成测试
- 推理引擎的性能基准测试
- 分布式训练场景的多GPU测试

### 性能优化
- 大模型训练时始终分析内存使用情况
- 内存受限场景使用梯度检查点
- 尽可能实现混合精度训练
- 使用预取和并行处理优化数据加载

## 配置管理

### YAML配置支持
```yaml
# swift_config.yaml
model: Qwen/Qwen2.5-7B-Instruct
dataset: custom_data
train_type: lora
learning_rate: 5e-5
batch_size: 2
gradient_accumulation_steps: 8
```

### 分布式训练环境变量
- `NPROC_PER_NODE`: 每个节点的进程数
- `MASTER_PORT`: 分布式训练通信端口
- `NNODES`: 总节点数
- `NODE_RANK`: 当前节点排名
- `MASTER_ADDR`: 主节点地址

## 硬件指南

### 按模型大小的GPU要求
- **< 7B模型**: 单张RTX 3080/4080（16GB+）
- **7B-13B模型**: 单张RTX 4090（24GB）或A100（40GB）
- **34B-70B模型**: 多GPU（2-4张A100/H100）张量并行
- **100B+模型**: 跨多节点Megatron并行训练

### 内存优化
- 使用QLoRA进行4比特量化训练
- 大模型实现梯度检查点
- GPU内存受限时启用CPU卸载
- 使用DeepSpeed ZeRO进行分布式内存优化

## 文档标准

### 多语言支持
- **主要**: 英文文档在 `docs/source_en/`
- **中文**: `docs/source_zh/` 面向中文用户
- **API参考**: 从文档字符串自动生成
- **示例**: `examples/` 目录中的全面示例

### 文档更新
- 主要功能发布时更新README.md
- 新模型集成时添加模型特定文档
- 在 `docs/source_en/` 中维护版本变更日志
- 包含性能基准测试和硬件要求

## Web界面

启动零门槛训练Web界面：
```bash
# 英文界面
SWIFT_UI_LANG=en swift web-ui

# 中文界面
SWIFT_UI_LANG=zh swift web-ui
```

Web界面提供：
- 实时训练监控
- 交互式参数调优
- 模型比较和评估
- 可视化训练进度跟踪

## 特殊考虑

### 多模态模型
- 支持视觉语言模型（Qwen-VL、LLaVA、InternVL）
- 处理图像、视频和音频预处理
- 实现模态特定的数据加载器
- 支持跨模态训练目标

### 模型量化
- AWQ（激活感知权重量化）
- GPTQ（训练后量化）
- BNB（BitsAndBytes量化）
- FP8（8比特浮点）
- 确保量化模型保持推理兼容性

### Megatron集成
- 100B+参数模型的大规模并行训练
- 张量、流水线和数据并行
- 支持200+大语言模型和100+多模态模型
- 简化的Mcore-Bridge接口便于使用

## 社区与支持

- **GitHub Issues**: 报告错误和请求功能
- **Discord社区**: 实时讨论和支持
- **微信群**: 中文用户社区
- **魔搭ModelScope**: 模型共享和协作

## 许可证

Apache License 2.0 - 详细信息请参见 [LICENSE](LICENSE) 文件。

---

*此CLAUDE.md文件作为导航中心。特定组件的详细指南，请参考各目录中的专门CLAUDE.md文件。*