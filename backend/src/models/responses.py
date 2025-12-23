from __future__ import annotations
# API响应模型
"""
MS-SWIFT 训练平台 API 响应模型
统一的响应格式和错误处理
"""

from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from uuid import UUID

from pydantic import BaseModel, Field
from .requests import ModelConfiguration, TrainingParameters


class BaseResponse(BaseModel):
    """基础响应模型"""
    success: bool = Field(..., description="操作是否成功")
    message: str = Field(..., description="响应消息")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    request_id: Optional[str] = Field(None, description="请求ID")


class ErrorResponse(BaseResponse):
    """错误响应"""
    success: bool = Field(False, description="操作失败")
    error_code: Optional[str] = Field(None, description="错误代码")
    error_type: Optional[str] = Field(None, description="错误类型")
    details: Optional[Dict[str, Any]] = Field(None, description="错误详情")
    stack_trace: Optional[str] = Field(None, description="错误堆栈")


class SuccessResponse(BaseResponse):
    """成功响应"""
    success: bool = Field(True, description="操作成功")


class PaginatedResponse(BaseResponse):
    """分页响应"""
    page: int = Field(..., ge=1, description="当前页码")
    page_size: int = Field(..., ge=1, le=100, description="每页大小")
    total: int = Field(..., ge=0, description="总记录数")
    total_pages: int = Field(..., ge=0, description="总页数")
    has_next: bool = Field(..., description="是否有下一页")
    has_prev: bool = Field(..., description="是否有上一页")


# 训练相关响应
class TrainingJobResponse(BaseResponse):
    """训练任务创建响应"""
    jobId: str = Field(..., description="训练任务ID")
    status: str = Field(..., pattern="^(PENDING|RUNNING|COMPLETED|FAILED|STOPPED)$")
    createdAt: datetime = Field(..., description="创建时间")
    estimatedDuration: Optional[int] = Field(None, description="预计时长(秒)")


class TrainingJobDetails(BaseResponse):
    """训练任务详情响应"""
    jobId: str = Field(..., description="训练任务ID")
    jobName: Optional[str] = Field(None, description="任务名称")
    status: str = Field(..., description="任务状态")
    progress: 'TrainingProgress' = Field(..., description="训练进度")
    modelConfiguration: ModelConfiguration = Field(..., description="模型配置")
    resourceAllocation: 'ResourceAllocation' = Field(..., description="资源分配")
    createdAt: datetime = Field(..., description="创建时间")
    updatedAt: datetime = Field(..., description="更新时间")
    startedAt: Optional[datetime] = Field(None, description="开始时间")
    completedAt: Optional[datetime] = Field(None, description="完成时间")
    errorMessage: Optional[str] = Field(None, description="错误消息")
    logs: List[str] = Field(default_factory=list, description="日志记录")


class TrainingProgress(BaseModel):
    """训练进度"""
    currentEpoch: int = Field(..., ge=0, description="当前轮次")
    currentStep: int = Field(..., ge=0, description="当前步数")
    totalSteps: int = Field(..., ge=0, description="总步数")
    trainingLoss: Optional[float] = Field(None, description="训练损失")
    validationLoss: Optional[float] = Field(None, description="验证损失")
    accuracy: Optional[float] = Field(None, description="准确率")
    perplexity: Optional[float] = Field(None, description="困惑度")
    learningRate: Optional[float] = Field(None, description="当前学习率")
    estimatedTimeRemaining: Optional[int] = Field(None, description="剩余时间(秒)")
    timestamp: datetime = Field(..., description="进度时间戳")
    metrics: Dict[str, float] = Field(default_factory=dict, description="其他指标")


class ResourceAllocation(BaseModel):
    """资源分配"""
    gpuIds: List[str] = Field(default_factory=list, description="分配的GPU IDs")
    cpuCores: int = Field(..., ge=0, description="分配的CPU核心数")
    memoryGB: float = Field(..., ge=0.0, description="分配的内存(GB)")
    diskSpaceGB: float = Field(..., ge=0.0, description="分配的磁盘空间(GB)")
    utilizationPercentage: float = Field(..., ge=0.0, le=100.0, description="资源利用率")
    nodeInfo: Dict[str, Any] = Field(default_factory=dict, description="节点信息")


class TrainingJobListResponse(PaginatedResponse):
    """训练任务列表响应"""
    jobs: List[TrainingJobDetails] = Field(default_factory=list, description="训练任务列表")


class TrainingControlResponse(BaseResponse):
    """训练控制响应"""
    jobId: str = Field(..., description="训练任务ID")
    previousStatus: str = Field(..., description="原状态")
    newStatus: str = Field(..., description="新状态")
    action: str = Field(..., description="执行的动作")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# 模型相关响应
class ModelConfigurationResponse(BaseResponse):
    """模型配置响应"""
    configuration: ModelConfiguration = Field(..., description="模型配置")
    format: str = Field(..., description="返回格式")


class ModelTemplateResponse(BaseResponse):
    """模型模板响应"""
    templates: List['ModelTemplate'] = Field(default_factory=list, description="模板列表")


class ModelTemplate(BaseModel):
    """模型模板"""
    templateId: str = Field(..., description="模板ID")
    templateName: str = Field(..., description="模板名称")
    description: str = Field(..., description="模板描述")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="模板参数")
    defaultValues: Dict[str, Any] = Field(default_factory=dict, description="默认值")
    supportedModels: List[str] = Field(default_factory=list, description="支持的模型")


class ModelValidationResponse(BaseResponse):
    """模型验证响应"""
    isValid: bool = Field(..., description="是否有效")
    errors: List['ValidationError'] = Field(default_factory=list, description="验证错误")
    warnings: List[str] = Field(default_factory=list, description="验证警告")


class ValidationError(BaseModel):
    """验证错误"""
    parameter: str = Field(..., description="参数名称")
    message: str = Field(..., description="错误消息")
    value: Any = Field(..., description="当前值")
    expected: Any = Field(..., description="期望值")
    severity: str = Field(..., pattern="^(error|warning)$", description="严重程度")


class AvailableModelsResponse(BaseResponse):
    """可用模型响应"""
    models: List['ModelInfo'] = Field(default_factory=list, description="可用模型列表")


class ModelInfo(BaseModel):
    """模型信息"""
    modelId: str = Field(..., description="模型ID")
    modelName: str = Field(..., description="模型名称")
    modelType: str = Field(..., description="模型类型")
    template: str = Field(..., description="对话模板")
    supportedTuners: List[str] = Field(default_factory=list, description="支持的微调方法")
    quantizationOptions: List[str] = Field(default_factory=list, description="量化选项")
    size: str = Field(..., description="模型大小")
    memoryRequirement: float = Field(..., description="内存需求(GB)")
    description: str = Field(..., description="模型描述")


# 数据集相关响应
class AvailableDatasetsResponse(BaseResponse):
    """可用数据集响应"""
    datasets: List['DatasetInfo'] = Field(default_factory=list, description="可用数据集列表")


class DatasetInfo(BaseModel):
    """数据集信息"""
    datasetId: str = Field(..., description="数据集ID")
    datasetName: str = Field(..., description="数据集名称")
    datasetType: str = Field(..., description="数据集类型")
    samples: int = Field(..., ge=0, description="样本数量")
    validationSplit: float = Field(..., ge=0.0, le=1.0, description="验证集比例")
    format: str = Field(..., description="数据格式")
    description: str = Field(..., description="数据集描述")
    size: str = Field(..., description="数据集大小")
    languages: List[str] = Field(default_factory=list, description="支持的语言")


# 监控相关响应
class TrainingProgressEvent(BaseModel):
    """训练进度事件"""
    eventType: str = Field(..., description="事件类型")
    timestamp: datetime = Field(..., description="事件时间戳")
    data: Dict[str, Any] = Field(default_factory=dict, description="事件数据")
    jobId: str = Field(..., description="训练任务ID")
    message: str = Field(..., description="事件消息")
    details: Dict[str, Any] = Field(default_factory=dict, description="事件详情")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="事件元数据")
    eventId: str = Field(..., description="事件ID")


class ResourceUpdateEvent(BaseModel):
    """资源更新事件"""
    eventType: str = Field(..., description="事件类型")
    timestamp: datetime = Field(..., description="更新时间戳")
    data: 'ResourceData' = Field(..., description="资源数据")
    jobId: str = Field(..., description="训练任务ID")


class ResourceData(BaseModel):
    """资源数据"""
    utilizationPercentage: float = Field(..., ge=0.0, le=100.0, description="资源利用率")
    availableResources: Dict[str, Any] = Field(default_factory=dict, description="可用资源")
    allocatedResources: Dict[str, Any] = Field(default_factory=dict, description="已分配资源")


class ErrorEvent(BaseModel):
    """错误事件"""
    eventType: str = Field(..., description="事件类型")
    timestamp: datetime = Field(..., description="错误时间戳")
    data: 'ErrorData' = Field(..., description="错误数据")
    jobId: str = Field(..., description="训练任务ID")
    severity: str = Field(..., pattern="^(fatal|error|warning)$", description="错误严重程度")


class ErrorData(BaseModel):
    """错误数据"""
    errorType: str = Field(..., description="错误类型")
    errorMessage: str = Field(..., description="错误消息")
    stackTrace: Optional[str] = Field(None, description="错误堆栈")
    recoverable: bool = Field(..., description="是否可恢复")


class SystemMetricsResponse(BaseResponse):
    """系统指标响应"""
    cpuUsage: float = Field(..., ge=0.0, le=100.0, description="CPU使用率")
    memoryUsage: float = Field(..., ge=0.0, le=100.0, description="内存使用率")
    diskUsage: float = Field(..., ge=0.0, le=100.0, description="磁盘使用率")
    gpuUsage: List['GPUUsage'] = Field(default_factory=list, description="GPU使用情况")
    activeTrainingJobs: int = Field(..., ge=0, description="活跃训练任务数")
    queuedJobs: int = Field(..., ge=0, description="队列中的任务数")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class GPUUsage(BaseModel):
    """GPU使用情况"""
    gpuId: str = Field(..., description="GPU ID")
    name: str = Field(..., description="GPU名称")
    memoryUsed: float = Field(..., ge=0.0, description="已用显存(GB)")
    memoryTotal: float = Field(..., ge=0.0, description="总显存(GB)")
    utilization: float = Field(..., ge=0.0, le=100.0, description="GPU利用率")
    temperature: Optional[float] = Field(None, description="GPU温度")
    powerUsage: Optional[float] = Field(None, description="功耗(W)")


# 解决前向引用
TrainingJobDetails.model_rebuild()
ModelValidationResponse.model_rebuild()
AvailableModelsResponse.model_rebuild()
AvailableDatasetsResponse.model_rebuild()
ModelTemplateResponse.model_rebuild()
ResourceUpdateEvent.model_rebuild()
ErrorEvent.model_rebuild()
SystemMetricsResponse.model_rebuild()


# 导出相关响应
class ExportResponse(BaseResponse):
    """模型导出响应"""
    exportId: str = Field(..., description="导出任务ID")
    outputPath: str = Field(..., description="输出路径")
    format: str = Field(..., description="导出格式")
    size: Optional[str] = Field(None, description="导出模型大小")
    status: str = Field(..., pattern="^(PENDING|RUNNING|COMPLETED|FAILED)$", description="导出状态")


# 统计相关响应
class TrainingStatisticsResponse(BaseResponse):
    """训练统计响应"""
    totalJobs: int = Field(..., ge=0, description="总任务数")
    completedJobs: int = Field(..., ge=0, description="完成任务数")
    failedJobs: int = Field(..., ge=0, description="失败任务数")
    runningJobs: int = Field(..., ge=0, description="运行中任务数")
    averageTrainingTime: Optional[float] = Field(None, description="平均训练时间(小时)")
    successRate: float = Field(..., ge=0.0, le=1.0, description="成功率")
    totalTrainingHours: float = Field(..., ge=0.0, description="总训练时长(小时)")


# 健康检查响应
class HealthCheckResponse(BaseResponse):
    """健康检查响应"""
    status: str = Field(..., pattern="^(healthy|unhealthy|degraded)$", description="服务状态")
    version: str = Field(..., description="服务版本")
    uptime: float = Field(..., ge=0.0, description="运行时间(秒)")
    services: Dict[str, bool] = Field(default_factory=dict, description="服务状态")
    dependencies: Dict[str, bool] = Field(default_factory=dict, description="依赖状态")
