// API服务
/**
 * MS-SWIFT 训练平台 API 服务
 * 提供与后端API的交互功能
 */

import axios, { AxiosInstance, AxiosResponse, AxiosError } from 'axios';
import { io, Socket } from 'socket.io-client';
import { EventSourcePolyfill } from 'event-source-polyfill';

import type {
  TrainingJobRequest,
  TrainingJobResponse,
  TrainingJobDetails,
  TrainingControlRequest,
  TrainingControlResponse,
  TrainingProgressEvent,
  ModelConfigurationRequest,
  ModelConfigurationResponse,
  ModelTemplateResponse,
  ModelValidationRequest,
  ModelValidationResponse,
  AvailableModelsResponse,
  AvailableDatasetsResponse,
  SystemMetricsResponse,
  TrainingStatisticsResponse,
  HealthCheckResponse,
  PaginatedResponse
} from '@/types/api';

// API配置
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
const WS_BASE_URL = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000';

// 创建axios实例
const createApiClient = (): AxiosInstance => {
  const client = axios.create({
    baseURL: API_BASE_URL,
    timeout: 30000,
    headers: {
      'Content-Type': 'application/json',
    },
  });

  // 请求拦截器
  client.interceptors.request.use(
    (config) => {
      // 添加请求时间戳
      config.metadata = { startTime: Date.now() };

      // 添加认证token（如果有的话）
      const token = localStorage.getItem('auth_token');
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }

      console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`, config.data);
      return config;
    },
    (error) => {
      console.error('[API] Request error:', error);
      return Promise.reject(error);
    }
  );

  // 响应拦截器
  client.interceptors.response.use(
    (response: AxiosResponse) => {
      // 计算请求时间
      const duration = Date.now() - (response.config.metadata?.startTime || Date.now());
      console.log(`[API] ${response.config.method?.toUpperCase()} ${response.config.url} - ${duration}ms`, response.data);

      return response;
    },
    (error: AxiosError) => {
      const duration = Date.now() - (error.config?.metadata?.startTime || Date.now());

      if (error.response) {
        console.error(`[API] ${error.config?.method?.toUpperCase()} ${error.config?.url} - ${duration}ms - ${error.response.status}`, error.response.data);
      } else if (error.request) {
        console.error(`[API] ${error.config?.method?.toUpperCase()} ${error.config?.url} - ${duration}ms - Network Error`);
      } else {
        console.error(`[API] ${error.config?.method?.toUpperCase()} ${error.config?.url} - ${duration}ms - Request Setup Error`);
      }

      return Promise.reject(error);
    }
  );

  return client;
};

// API客户端实例
const apiClient = createApiClient();

// WebSocket连接管理
class WebSocketManager {
  private connections: Map<string, Socket> = new Map();

  connect(jobId: string): Socket {
    if (this.connections.has(jobId)) {
      return this.connections.get(jobId)!;
    }

    const socket = io(`${WS_BASE_URL}/api/v1/training/${jobId}/ws`, {
      transports: ['websocket'],
      upgrade: false,
    });

    socket.on('connect', () => {
      console.log(`[WebSocket] Connected to job ${jobId}`);
    });

    socket.on('disconnect', () => {
      console.log(`[WebSocket] Disconnected from job ${jobId}`);
      this.connections.delete(jobId);
    });

    socket.on('error', (error) => {
      console.error(`[WebSocket] Error for job ${jobId}:`, error);
    });

    this.connections.set(jobId, socket);
    return socket;
  }

  disconnect(jobId: string): void {
    const socket = this.connections.get(jobId);
    if (socket) {
      socket.disconnect();
      this.connections.delete(jobId);
    }
  }

  disconnectAll(): void {
    this.connections.forEach((socket, jobId) => {
      socket.disconnect();
    });
    this.connections.clear();
  }
}

export const wsManager = new WebSocketManager();

// 训练API服务
export class TrainingApiService {
  // 创建训练任务
  static async createTrainingJob(request: TrainingJobRequest): Promise<TrainingJobResponse> {
    const response = await apiClient.post<TrainingJobResponse>('/api/v1/training/', request);
    return response.data;
  }

  // 获取训练任务详情
  static async getTrainingJob(jobId: string): Promise<TrainingJobDetails> {
    const response = await apiClient.get<TrainingJobDetails>(`/api/v1/training/${jobId}`);
    return response.data;
  }

  // 获取训练任务列表
  static async getTrainingJobs(
    status?: string,
    page: number = 1,
    pageSize: number = 20
  ): Promise<PaginatedResponse<TrainingJobDetails>> {
    const params = new URLSearchParams({
      page: page.toString(),
      page_size: pageSize.toString(),
    });

    if (status) {
      params.append('status', status);
    }

    const response = await apiClient.get(`/api/v1/training/?${params}`);
    return response.data;
  }

  // 控制训练任务
  static async controlTrainingJob(
    jobId: string,
    request: TrainingControlRequest
  ): Promise<TrainingControlResponse> {
    const response = await apiClient.post<TrainingControlResponse>(
      `/api/v1/training/${jobId}/control`,
      request
    );
    return response.data;
  }

  // 删除训练任务
  static async deleteTrainingJob(jobId: string, force: boolean = false): Promise<any> {
    const params = force ? '?force=true' : '';
    const response = await apiClient.delete(`/api/v1/training/${jobId}${params}`);
    return response.data;
  }

  // 获取训练事件流
  static getTrainingEventStream(jobId: string): EventSource {
    const url = `${API_BASE_URL}/api/v1/training/${jobId}/events`;

    return new EventSourcePolyfill(url, {
      headers: {
        'Cache-Control': 'no-cache',
        'Connection': 'keep-alive',
      },
      withCredentials: true,
    });
  }

  // WebSocket训练更新
  static subscribeToTrainingUpdates(
    jobId: string,
    onMessage: (event: any) => void,
    onError: (error: any) => void,
    onClose: () => void
  ): () => void {
    const socket = wsManager.connect(jobId);

    socket.on('message', onMessage);
    socket.on('error', onError);
    socket.on('close', onClose);

    // 发送ping保持连接
    const pingInterval = setInterval(() => {
      socket.emit('ping');
    }, 30000);

    // 返回清理函数
    return () => {
      clearInterval(pingInterval);
      socket.off('message', onMessage);
      socket.off('error', onError);
      socket.off('close', onClose);
      wsManager.disconnect(jobId);
    };
  }
}

// 模型API服务
export class ModelApiService {
  // 获取可用模型
  static async getAvailableModels(
    search?: string,
    modelType?: string
  ): Promise<AvailableModelsResponse> {
    const params = new URLSearchParams();
    if (search) params.append('search', search);
    if (modelType) params.append('model_type', modelType);

    const url = params.toString() ? `/api/v1/models/?${params}` : '/api/v1/models/';
    const response = await apiClient.get<AvailableModelsResponse>(url);
    return response.data;
  }

  // 获取可用数据集
  static async getAvailableDatasets(
    datasetType?: string,
    language?: string
  ): Promise<AvailableDatasetsResponse> {
    const params = new URLSearchParams();
    if (datasetType) params.append('dataset_type', datasetType);
    if (language) params.append('language', language);

    const url = params.toString() ? `/api/v1/models/datasets?${params}` : '/api/v1/models/datasets';
    const response = await apiClient.get<AvailableDatasetsResponse>(url);
    return response.data;
  }

  // 获取模型配置
  static async getModelConfiguration(
    modelId: string,
    template?: string,
    format: 'json' | 'yaml' = 'json'
  ): Promise<ModelConfigurationResponse> {
    const params = new URLSearchParams({
      format,
    });

    if (template) {
      params.append('template', template);
    }

    const response = await apiClient.get<ModelConfigurationResponse>(
      `/api/v1/models/${modelId}/config?${params}`
    );
    return response.data;
  }

  // 获取模型模板
  static async getModelTemplates(modelId?: string): Promise<ModelTemplateResponse> {
    const params = modelId ? new URLSearchParams({ model_id: modelId }) : '';
    const url = params.toString() ? `/api/v1/models/templates?${params}` : '/api/v1/models/templates';

    const response = await apiClient.get<ModelTemplateResponse>(url);
    return response.data;
  }

  // 验证模型配置
  static async validateModelConfiguration(
    request: ModelValidationRequest
  ): Promise<ModelValidationResponse> {
    const response = await apiClient.post<ModelValidationResponse>(
      '/api/v1/models/validate',
      request
    );
    return response.data;
  }

  // 获取模型硬件需求
  static async getHardwareRequirements(modelId: string): Promise<any> {
    const response = await apiClient.get(`/api/v1/models/${modelId}/hardware`);
    return response.data;
  }

  // 获取模型微调指南
  static async getTuningGuide(
    modelId: string,
    tuningType: string = 'lora'
  ): Promise<any> {
    const params = new URLSearchParams({ tuning_type: tuningType });
    const response = await apiClient.get(`/api/v1/models/${modelId}/tuning-guide?${params}`);
    return response.data;
  }
}

// 监控API服务
export class MonitoringApiService {
  // 获取系统指标
  static async getSystemMetrics(): Promise<SystemMetricsResponse> {
    const response = await apiClient.get<SystemMetricsResponse>('/api/v1/monitoring/system');
    return response.data;
  }

  // 获取训练统计
  static async getTrainingStatistics(): Promise<TrainingStatisticsResponse> {
    const response = await apiClient.get<TrainingStatisticsResponse>('/api/v1/monitoring/statistics');
    return response.data;
  }

  // 健康检查
  static async healthCheck(): Promise<HealthCheckResponse> {
    const response = await apiClient.get<HealthCheckResponse>('/health');
    return response.data;
  }
}

// API错误处理
export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status?: number,
    public readonly code?: string,
    public readonly details?: any
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

// 统一的错误处理函数
export const handleApiError = (error: any): ApiError => {
  if (error instanceof AxiosError) {
    if (error.response) {
      // 服务器响应了错误状态码
      const { data, status } = error.response;
      return new ApiError(
        data?.message || data?.detail || '服务器错误',
        status,
        data?.error_code,
        data?.details
      );
    } else if (error.request) {
      // 请求发出但没有收到响应
      return new ApiError(
        '网络连接失败，请检查网络设置',
        0,
        'NETWORK_ERROR'
      );
    }
  }

  if (error instanceof ApiError) {
    return error;
  }

  // 未知错误
  return new ApiError(
    error?.message || '未知错误',
    error?.status,
    error?.code,
    error?.details
  );
};

// API响应处理工具
export const ApiResponseHandler = {
  isSuccess: <T>(response: { success: boolean }): response is { success: true } & T => {
    return response.success === true;
  },

  extractData: <T>(response: { success: boolean; data?: T }): T | undefined => {
    return response.success && response.data ? response.data : undefined;
  },

  extractError: (error: any): string => {
    const apiError = handleApiError(error);
    return apiError.message;
  },
};

// 导出默认配置
export default {
  apiClient,
  wsManager,
  TrainingApiService,
  ModelApiService,
  MonitoringApiService,
  handleApiError,
  ApiResponseHandler,
};