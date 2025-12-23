# Feature Specification: Frontend-Backend Separation for Training Module

**Feature Branch**: `001-training-fe-be-sep`
**Created**: 2025-11-28
**Status**: Draft
**Input**: User description: "frontend-backend separation for training module"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Training Job Management (Priority: P1)

用户可以通过现代化的Web界面创建、监控和管理模型训练任务，而不依赖当前的Gradio界面。

**Why this priority**: 核心功能，直接影响ML工程师和研究人员的工作效率，是前后端分离的基础需求

**Independent Test**: 可以通过创建训练任务、启动后台训练进程、实时监控训练进度来独立测试，验证用户能完整体验训练工作流程

**Acceptance Scenarios**:

1. **Given** 用户在训练配置界面选择模型和数据集，**When** 用户点击"开始训练"，**Then** 系统通过API启动后台训练任务并返回任务ID，用户可以关闭浏览器后训练继续运行

2. **Given** 训练任务正在运行，**When** 用户访问训练监控页面，**Then** 界面实时显示训练进度、损失曲线、资源使用情况，无需刷新页面

3. **Given** 训练任务完成或失败，**When** 用户查看任务列表，**Then** 界面显示任务状态（已完成/失败/运行中）并提供相应的操作选项（下载模型、查看日志、重新训练）

---

### User Story 2 - Model Configuration and Management (Priority: P1)

用户可以通过新的前端界面配置训练模型参数，包括选择预训练模型、设置微调方法、配置优化器参数，同时保持与现有Swift训练功能的完全兼容。

**Why this priority**: 模型配置是训练的基础功能，必须确保所有现有训练选项都能通过API访问，保证功能对等

**Independent Test**: 可以通过测试所有模型配置选项、验证配置的合法性、确保与后端训练服务正确通信来独立测试

**Acceptance Scenarios**:

1. **Given** 用户在模型配置页面，**When** 用户选择模型类型，**Then** 界面动态显示该模型支持的所有配置选项（微调方法、量化选项、模板类型等）

2. **Given** 用户配置了训练参数（学习率、批次大小、微调方法等），**When** 用户点击"验证配置"，**Then** 系统验证参数合法性并实时显示错误提示或警告信息

3. **Given** 用户保存配置模板，**When** 用户下次访问配置页面，**Then** 界面显示已保存的配置模板并允许快速加载

---

### User Story 3 - Real-time Training Monitoring (Priority: P2)

用户可以通过仪表板实时监控训练进度，查看性能指标，并在训练过程中进行必要的调整，提供比当前Gradio界面更好的用户体验。

**Why this priority**: 实时监控是提升用户体验的关键功能，让用户能够及时了解训练状态并做出决策，减少等待焦虑

**Independent Test**: 可以通过启动模拟训练任务、验证实时数据更新功能、测试图表渲染和性能指标显示来独立测试

**Acceptance Scenarios**:

1. **Given** 训练任务正在运行，**When** 用户访问监控仪表板，**Then** 界面显示实时更新的训练损失曲线、验证损失曲线、学习率变化等关键指标

2. **Given** 系统检测到训练异常（内存不足、梯度爆炸等），**When** 异常发生时，**Then** 界面立即显示警告信息并提供可能的解决方案建议

3. **Given** 用户需要暂停或停止训练，**When** 用户点击停止按钮，**Then** 系统优雅地停止训练过程，保存当前进度并释放资源

---

### User Story 4 - Multi-task Parallel Management (Priority: P2)

用户可以同时管理多个训练任务，在不同GPU上运行不同的训练实验，提高资源利用效率和实验吞吐量。

**Why this priority**: 对于需要运行多个实验的用户来说，并行任务管理是提升效率的重要功能，充分利用多GPU资源

**Independent Test**: 可以通过创建多个训练任务、分配不同GPU资源、验证并行执行不会相互干扰来独立测试

**Acceptance Scenarios**:

1. **Given** 用户有多个可用GPU，**When** 用户创建多个训练任务，**Then** 系统允许用户为每个任务分配指定的GPU并显示资源使用情况

2. **Given** 多个训练任务同时运行，**When** 用户查看任务列表，**Then** 界面显示所有任务的实时状态和资源占用情况

3. **Given** 某个训练任务完成，**When** 任务完成时，**Then** 系统自动释放占用的GPU资源并通知用户可以启动新的训练任务

---

### Edge Cases

- 当网络连接中断时，前端如何处理训练监控数据的断连重连？
- 如果后端API服务暂时不可用，前端如何提供降级服务？
- 当训练过程中GPU资源被其他进程占用时，系统如何处理资源冲突？
- 如何处理用户浏览器意外关闭或页面刷新时的训练状态同步？
- 当模型文件过大或数据集加载时间过长时，前端如何提供良好的用户体验反馈？

## Requirements *(mandatory)*

### Functional Requirements

#### 前后端分离要求
- **FR-001**: Frontend MUST communicate with backend exclusively through RESTful APIs，不直接调用Swift训练代码
- **FR-002**: Backend MUST expose all existing Swift training functionality as separate API endpoints，保持完全功能对等
- **FR-003**: Frontend MUST maintain functional parity with existing Gradio training interface，支持所有现有训练配置选项
- **FR-004**: System MUST support asynchronous processing for long-running training tasks，允许用户关闭界面
- **FR-005**: Frontend MUST provide real-time progress updates for background training operations through WebSocket或Server-Sent Events

#### API设计要求
- **FR-006**: All training API endpoints MUST follow OpenAI-compatible request/response patterns，提供标准的HTTP状态码和错误格式
- **FR-007**: System MUST implement proper API versioning (e.g., /v1/training/, /v1/models/)，支持向后兼容
- **FR-008**: Training API endpoints MUST include comprehensive error handling with meaningful error codes and user-friendly messages
- **FR-009**: System MUST support both synchronous API responses (配置验证)和异步流式响应(训练进度)
- **FR-010**: All training APIs MUST include appropriate rate limiting and resource validation以防止资源滥用

#### 用户体验要求
- **FR-011**: Frontend interface MUST be responsive and provide immediate feedback for user actions，避免长时间等待
- **FR-012**: System MUST support multiple concurrent training users without resource conflicts，实现正确的资源隔离
- **FR-013**: Frontend MUST implement progressive loading for large model lists and datasets，提供快速初始加载体验
- **FR-014**: System MUST maintain session state and allow users to resume interrupted workflows across browser sessions
- **FR-015**: Frontend MUST be deployable as a static site supporting both development and production builds

#### 训练功能要求
- **FR-016**: Backend MUST support all existing training methods (SFT, LoRA, QLoRA, DoRA, GaLore) through API
- **FR-017**: System MUST expose configuration options for optimizers (AdamW, Adafactor), learning rate schedules, and gradient accumulation
- **FR-018**: Training API MUST support distributed training configurations (DeepSpeed, Megatron) through parameterized requests
- **FR-019**: System MUST provide checkpoint management APIs for saving, loading, and listing training checkpoints
- **FR-020**: Training API MUST integrate with existing model registry and template system for seamless model selection

#### 性能和可扩展性要求
- **FR-021**: Backend training services MUST support horizontal scaling across multiple GPU nodes and machines
- **FR-022**: System MUST implement efficient GPU resource management and allocation to maximize utilization
- **FR-023**: Frontend bundle sizes MUST be optimized for fast loading times under various network conditions
- **FR-024**: Backend MUST handle concurrent training task processing without resource conflicts or interference
- **FR-025**: System MUST implement proper resource monitoring and health checking for training services

#### 数据管理要求
- **FR-026**: System MUST support dataset upload, validation, and preprocessing through API endpoints
- **FR-027**: Training API MUST support various dataset formats (JSONL, JSON, CSV) with proper validation
- **FR-028**: System MUST provide data preview and statistics before training starts
- **FR-029**: Frontend MUST support dataset browsing and filtering with search capabilities

#### 安全和监控要求
- **FR-030**: All training API endpoints MUST implement proper authentication and authorization mechanisms
- **FR-031**: System MUST log all training operations with audit trails for compliance and debugging
- **FR-032**: Frontend MUST sanitize all user inputs before sending to backend APIs
- **FR-033**: System MUST provide admin-level monitoring and management capabilities for training resources

### Key Entities

- **TrainingJob**: Represents a training task with configuration, status, progress, and results. Key attributes include job ID, model configuration, dataset information, training parameters, current epoch, loss values, GPU allocation, and completion status.

- **ModelConfiguration**: Encapsulates model selection and training parameters including model type, template, tokenizer settings, quantization options, LoRA configuration, optimizer settings, and training hyperparameters.

- **TrainingProgress**: Real-time training metrics including current epoch, step count, training loss, validation loss, learning rate, GPU utilization, memory usage, and estimated time remaining.

- **UserSession**: Manages user authentication state, preferences, saved configurations, and active training jobs across frontend sessions.

- **ResourceAllocation**: Tracks GPU and CPU resource allocation across training jobs, preventing conflicts and optimizing utilization.

- **Checkpoint**: Represents saved training states with metadata including epoch, step count, model weights, optimizer state, and configuration snapshot.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Training job creation and configuration completion time reduced by 50% compared to current Gradio interface
- **SC-002**: System supports 100+ concurrent training users without performance degradation beyond 10%
- **SC-003**: Training progress updates are received by frontend with latency under 500ms
- **SC-004**: Frontend initial load time is under 3 seconds on standard broadband connections
- **SC-005**: 99% of existing Swift training functionality is accessible through REST APIs
- **SC-006**: Training resource utilization improves by 30% through better GPU allocation and management
- **SC-007**: User error rates in training configuration reduced by 60% through improved validation and feedback
- **SC-008**: System maintains 99.9% uptime for training services during normal operations
- **SC-009**: Training jobs can be paused and resumed with state consistency 100% of the time
- **SC-010**: Multi-GPU training setup time reduced from hours to minutes through improved interface design

### Qualitative Outcomes

- **UC-001**: Users report significantly improved experience compared to current Gradio interface, citing better responsiveness and modern UI design
- **UC-002**: ML engineers can manage multiple training experiments simultaneously without cognitive overhead
- **UC-003**: Training workflows become more accessible to team members with varying technical expertise levels
- **UC-004**: System enables easier training automation and integration with existing ML pipelines
- **UC-005**: Users can confidently run long training jobs with reliable monitoring and error handling