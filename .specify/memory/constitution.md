# MS-SWIFT 前后端分离架构宪章

<!-- Sync Impact Report:
Version change: 0.0.0 → 1.0.0
Modified principles: N/A (new constitution)
Added sections: 前后端分离架构原则, 用户体验优先, API设计规范, 渐进式迁移策略
Removed sections: N/A
Templates requiring updates: ✅ plan-template.md, ✅ spec-template.md, ✅ tasks-template.md
Follow-up TODOs: None
-->

## 核心原则

### I. 前后端分离架构 (FRONTEND-BACKEND SEPARATION)

MS-SWIFT MUST implement a clean frontend-backend separation architecture where the frontend is a pure user interface layer that communicates with backend services through well-defined APIs. The backend exposes all ML functionality (training, inference, evaluation, export) as RESTful APIs, while the frontend focuses solely on user experience and interface presentation. This separation enables independent development, deployment, and scaling of frontend and backend components.

### II. 用户体验优先 (USER EXPERIENCE FIRST)

All features MUST prioritize user experience through responsive, intuitive interfaces that maintain functional parity with the existing Gradio-based WebUI. The frontend SHOULD provide real-time feedback, progressive loading, and offline capability where possible. User interactions MUST be immediate, with background processing handled asynchronously to maintain interface responsiveness.

### III. API设计规范 (API DESIGN STANDARDS)

All backend APIs MUST follow OpenAI-compatible standards with consistent request/response patterns, comprehensive error handling, and versioning support. APIs MUST be self-documenting with OpenAPI/Swagger specifications, supporting both synchronous and streaming responses. Each API endpoint MUST include proper authentication, rate limiting, and monitoring capabilities.

### IV. 渐进式迁移策略 (INCREMENTAL MIGRATION STRATEGY)

The transition from Gradio to separated architecture MUST follow an incremental migration approach where existing functionality remains operational during the transition. Each feature module (training, inference, evaluation, export) MUST be migrated independently, with thorough testing at each stage. The Gradio WebUI MUST remain available as a fallback during the migration period.

### V. 性能与可扩展性 (PERFORMANCE & SCALABILITY)

Frontend applications MUST be optimized for performance with efficient bundle sizes, lazy loading, and caching strategies. Backend services MUST support horizontal scaling, load balancing, and efficient resource utilization. The architecture MUST support concurrent users and processing multiple ML tasks simultaneously without resource conflicts.

## 技术约束

### 前端技术栈 (FRONTEND TECHNOLOGY CONSTRAINTS)

Frontend development MUST use modern web technologies with React/Next.js as the primary framework. State management MUST use Redux Toolkit or similar for predictable state handling. UI components SHOULD use Ant Design or similar component libraries for consistency. The frontend MUST be deployable as a static site and support both development and production builds.

### 后端服务架构 (BACKEND SERVICE ARCHITECTURE)

Backend services MUST use FastAPI with async/await patterns for high concurrency. Services MUST follow microservices architecture with clear service boundaries for training, inference, evaluation, and export functionalities. Each service MUST maintain its own database/state and communicate through well-defined APIs. All services MUST implement proper logging, monitoring, and health check endpoints.

### 数据流与状态管理 (DATA FLOW & STATE MANAGEMENT)

Data MUST flow unidirectionally from backend services through APIs to frontend state management. Frontend state MUST be derived from backend truth sources with optimistic updates where appropriate. Real-time updates MUST use WebSocket or Server-Sent Events for live training progress and system status. Caching MUST be implemented at both frontend and backend levels with proper cache invalidation strategies.

## 开发工作流

### API开发优先 (API-FIRST DEVELOPMENT)

All new features MUST start with API design and development before frontend implementation. API contracts MUST be defined using OpenAPI specifications with accompanying mock servers for frontend development. Backend services MUST be fully tested and documented before frontend integration. This approach ensures backend functionality remains accessible to any client application.

### 测试策略 (TESTING STRATEGY)

API endpoints MUST have comprehensive unit tests, integration tests, and contract tests. Frontend components MUST have component tests and end-to-end tests that verify complete user workflows. Performance tests MUST validate system behavior under expected loads. All tests MUST be automated and run in CI/CD pipelines.

### 部署与运维 (DEPLOYMENT & OPERATIONS)

Frontend and backend MUST be independently deployable with separate CI/CD pipelines. Backend services MUST support containerization with Docker and orchestration with Kubernetes. Monitoring and logging MUST be unified across frontend and backend with proper alerting for system failures. Rollback strategies MUST be in place for both frontend and backend deployments.

## 治理

### 架构治理 (ARCHITECTURE GOVERNANCE)

本宪章优先于所有其他开发实践。任何架构变更需要文档化、团队审批和迁移计划。所有PR和代码审查必须验证是否符合前后端分离原则。复杂度必须有明确的理由和更简单替代方案的分析。使用 `swift/CLAUDE.md` 和模块特定的CLAUDE.md文件作为运行时开发指导。

### 版本管理 (VERSION MANAGEMENT)

API版本必须遵循语义化版本控制（MAJOR.MINOR.PATCH）。破坏性变更必须在新的主版本中引入，并通过适当的通知期。向后兼容性必须在至少一个次要版本中保持。API弃用必须至少提前6个月通知。

### 合规性与安全 (COMPLIANCE & SECURITY)

所有API端点必须实施适当的认证和授权机制。敏感数据传输必须使用HTTPS加密。输入验证必须在所有API端点中实施。安全审计必须定期进行，发现的问题必须及时修复。访问日志必须记录用于安全监控和审计。

**版本**: 1.0.0 | **制定日期**: 2025-11-28 | **最后修订日期**: 2025-11-28