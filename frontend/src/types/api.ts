// API类型定义
/**
 * MS-SWIFT 训练平台 API 类型定义
 */

// 基础类型
export interface BaseResponse<T = any> {
  success: boolean;
  message: string;
  timestamp: string;
  request_id?: string;
}

export interface ErrorResponse extends BaseResponse {
  success: false;
  error_code?: string;
  error_type?: string;
  details?: Record<string, any>;
  stack_trace?: string;
}

export interface PaginatedResponse<T = any> extends BaseResponse {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
  data: T[];
}

// 训练相关类型
export interface TrainingJobRequest {
  modelId: string;
  datasetId: string;
  trainingParameters: TrainingParameters;
  jobName?: string;
  description?: string;
  tags: string[];
}

export interface TrainingParameters {
  learningRate: number;
  batchSize: number;
  epochs: number;
  optimizerType: 'adamw' | 'adam' | 'sgd';
  lrSchedulerType: 'cosine' | 'linear' | 'polynomial';
  warmupRatio: number;
  tunerType: 'full' | 'lora' | 'qlora' | 'dora' | 'galore';
  loraR: number;
  loraAlpha: number;
  loraDropout: number;
  maxSequenceLength: number;
  gradientAccumulationSteps: number;
  weightDecay: number;
  maxGradNorm: number;
  quantizationBits?: 4 | 8;
  quantizationType?: 'bnb' | 'gptq' | 'awq';
  distributed: boolean;
  numGpus: number;
  evaluationStrategy: 'no' | 'steps' | 'epoch';
  evalSteps: number;
  saveSteps: number;
  saveTotalLimit: number;
  loadBestModelAtEnd: boolean;
}

export interface TrainingJobResponse extends BaseResponse {
  jobId: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'STOPPED' | 'PAUSED';
  createdAt: string;
  estimatedDuration?: number;
}

export interface TrainingProgress {
  currentEpoch: number;
  currentStep: number;
  totalSteps: number;
  trainingLoss?: number;
  validationLoss?: number;
  accuracy?: number;
  perplexity?: number;
  learningRate?: number;
  estimatedTimeRemaining?: number;
  timestamp: string;
  metrics: Record<string, number>;
}

export interface ResourceAllocation {
  gpuIds: string[];
  cpuCores: number;
  memoryGB: number;
  diskSpaceGB: number;
  utilizationPercentage: number;
  nodeInfo: Record<string, any>;
}

export interface TrainingJobDetails extends BaseResponse {
  jobId: string;
  jobName?: string;
  status: string;
  progress: TrainingProgress;
  modelConfiguration: ModelConfiguration;
  resourceAllocation: ResourceAllocation;
  createdAt: string;
  updatedAt: string;
  startedAt?: string;
  completedAt?: string;
  errorMessage?: string;
  logs: string[];
}

export interface TrainingControlRequest {
  action: 'pause' | 'resume' | 'stop';
  reason?: string;
  force: boolean;
}

export interface TrainingControlResponse extends BaseResponse {
  jobId: string;
  previousStatus: string;
  newStatus: string;
  action: string;
  timestamp: string;
}

// 模型相关类型
export interface ModelConfiguration {
  modelId: string;
  modelName: string;
  modelType: string;
  template: string;
  templateConfig: Record<string, any>;
  supportedTuners: string[];
  quantizationOptions: string[];
  hardwareRequirements: HardwareRequirements;
  validationRules: ValidationRule[];
}

export interface HardwareRequirements {
  minMemoryGB: number;
  recommendedGPUs: string[];
  minVRAMGB: number;
}

export interface ValidationRule {
  parameter: string;
  condition: string;
  message: string;
}

export interface ModelConfigurationRequest {
  modelId: string;
  template?: string;
  format: 'json' | 'yaml';
}

export interface ModelConfigurationResponse extends BaseResponse {
  configuration: ModelConfiguration;
  format: string;
}

export interface ModelTemplate {
  templateId: string;
  templateName: string;
  description: string;
  parameters: Record<string, any>;
  defaultValues: Record<string, any>;
  supportedModels: string[];
}

export interface ModelTemplateResponse extends BaseResponse {
  templates: ModelTemplate[];
}

export interface ModelValidationRequest {
  modelConfiguration: ModelConfiguration;
}

export interface ModelValidationResponse extends BaseResponse {
  isValid: boolean;
  errors: ValidationError[];
  warnings: string[];
}

export interface ValidationError {
  parameter: string;
  message: string;
  value: any;
  expected: any;
  severity: 'error' | 'warning';
}

export interface ModelInfo {
  modelId: string;
  modelName: string;
  modelType: string;
  template: string;
  supportedTuners: string[];
  quantizationOptions: string[];
  size: string;
  memoryRequirement: number;
  description: string;
}

export interface AvailableModelsResponse extends BaseResponse {
  models: ModelInfo[];
}

// 数据集相关类型
export interface DatasetInfo {
  datasetId: string;
  datasetName: string;
  datasetType: string;
  samples: number;
  validationSplit: number;
  format: string;
  description: string;
  size: string;
  languages: string[];
}

export interface AvailableDatasetsResponse extends BaseResponse {
  datasets: DatasetInfo[];
}

// 监控相关类型
export interface TrainingProgressEvent {
  eventType: string;
  timestamp: string;
  data: Record<string, any>;
  jobId: string;
  message: string;
  details: Record<string, any>;
  metadata: Record<string, any>;
  eventId: string;
}

export interface SystemMetricsResponse extends BaseResponse {
  cpuUsage: number;
  memoryUsage: number;
  diskUsage: number;
  gpuUsage: GPUUsage[];
  activeTrainingJobs: number;
  queuedJobs: number;
  timestamp: string;
}

export interface GPUUsage {
  gpuId: string;
  name: string;
  memoryUsed: number;
  memoryTotal: number;
  utilization: number;
  temperature?: number;
  powerUsage?: number;
}

// 统计相关类型
export interface TrainingStatisticsResponse extends BaseResponse {
  totalJobs: number;
  completedJobs: number;
  failedJobs: number;
  runningJobs: number;
  averageTrainingTime?: number;
  successRate: number;
  totalTrainingHours: number;
}

// 健康检查类型
export interface HealthCheckResponse extends BaseResponse {
  status: 'healthy' | 'unhealthy' | 'degraded';
  version: string;
  uptime: number;
  services: Record<string, boolean>;
  dependencies: Record<string, boolean>;
}

// 枚举类型
export enum TrainingStatus {
  PENDING = 'PENDING',
  RUNNING = 'RUNNING',
  PAUSED = 'PAUSED',
  COMPLETED = 'COMPLETED',
  FAILED = 'FAILED',
  STOPPED = 'STOPPED'
}

export enum TunerType {
  FULL = 'full',
  LORA = 'lora',
  QLORA = 'qlora',
  DORA = 'dora',
  GALORE = 'galore'
}

export enum OptimizerType {
  ADAMW = 'adamw',
  ADAM = 'adam',
  SGD = 'sgd'
}

export enum LR_SCHEDULER {
  COSINE = 'cosine',
  LINEAR = 'linear',
  POLYNOMIAL = 'polynomial'
}

export enum QuantizationType {
  BNB = 'bnb',
  GPTQ = 'gptq',
  AWQ = 'awq'
}