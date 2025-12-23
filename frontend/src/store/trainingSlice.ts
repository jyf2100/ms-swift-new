// 训练状态管理
/**
 * MS-SWIFT 训练平台 Redux 状态管理
 * 管理训练相关的状态和操作
 */

import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { TrainingJobDetails, TrainingProgressEvent } from '@/types/api';
import { TrainingApiService } from '@/services/api';

// 异步操作
export const createTrainingJob = createAsyncThunk(
  'training/createJob',
  async (jobRequest: any, { rejectWithValue }) => {
    try {
      const response = await TrainingApiService.createTrainingJob(jobRequest);
      return response;
    } catch (error) {
      return rejectWithValue(error);
    }
  }
);

export const fetchTrainingJob = createAsyncThunk(
  'training/fetchJob',
  async (jobId: string, { rejectWithValue }) => {
    try {
      const response = await TrainingApiService.getTrainingJob(jobId);
      return response;
    } catch (error) {
      return rejectWithValue(error);
    }
  }
);

export const fetchTrainingJobs = createAsyncThunk(
  'training/fetchJobs',
  async (
    params: { status?: string; page?: number; pageSize?: number },
    { rejectWithValue }
  ) => {
    try {
      const response = await TrainingApiService.getTrainingJobs(
        params.status,
        params.page || 1,
        params.pageSize || 20
      );
      return response;
    } catch (error) {
      return rejectWithValue(error);
    }
  }
);

export const controlTrainingJob = createAsyncThunk(
  'training/controlJob',
  async (
    params: { jobId: string; request: any },
    { rejectWithValue }
  ) => {
    try {
      const response = await TrainingApiService.controlTrainingJob(
        params.jobId,
        params.request
      );
      return { jobId: params.jobId, ...response };
    } catch (error) {
      return rejectWithValue(error);
    }
  }
);

export const deleteTrainingJob = createAsyncThunk(
  'training/deleteJob',
  async (
    params: { jobId: string; force?: boolean },
    { rejectWithValue }
  ) => {
    try {
      await TrainingApiService.deleteTrainingJob(params.jobId, params.force);
      return { jobId: params.jobId };
    } catch (error) {
      return rejectWithValue(error);
    }
  }
);

// 状态接口定义
interface TrainingState {
  // 当前训练任务
  currentJob: TrainingJobDetails | null;
  currentJobLoading: boolean;
  currentJobError: string | null;

  // 训练任务列表
  jobsList: TrainingJobDetails[];
  jobsListLoading: boolean;
  jobsListError: string | null;
  currentPage: number;
  totalPages: number;
  totalJobs: number;

  // 实时事件
  liveEvents: TrainingProgressEvent[];
  connectedJobs: Set<string>;

  // 过滤条件
  statusFilter: string | null;

  // 操作状态
  createJobLoading: boolean;
  createJobError: string | null;

  controlJobLoading: Record<string, boolean>;
  controlJobError: Record<string, string>;

  deleteJobLoading: Record<string, boolean>;
  deleteJobError: Record<string, string>;
}

// 初始状态
const initialState: TrainingState = {
  currentJob: null,
  currentJobLoading: false,
  currentJobError: null,

  jobsList: [],
  jobsListLoading: false,
  jobsListError: null,
  currentPage: 1,
  totalPages: 1,
  totalJobs: 0,

  liveEvents: [],
  connectedJobs: new Set(),

  statusFilter: null,

  createJobLoading: false,
  createJobError: null,

  controlJobLoading: {},
  controlJobError: {},

  deleteJobLoading: {},
  deleteJobError: {},
};

// 训练切片
const trainingSlice = createSlice({
  name: 'training',
  initialState,
  reducers: {
    // 清除错误
    clearErrors: (state) => {
      state.currentJobError = null;
      state.jobsListError = null;
      state.createJobError = null;
      state.controlJobError = {};
      state.deleteJobError = {};
    },

    // 设置状态过滤
    setStatusFilter: (state, action: PayloadAction<string | null>) => {
      state.statusFilter = action.payload;
      state.currentPage = 1; // 重置页码
    },

    // 设置当前页
    setCurrentPage: (state, action: PayloadAction<number>) => {
      state.currentPage = action.payload;
    },

    // WebSocket事件处理
    connectToJob: (state, action: PayloadAction<string>) => {
      state.connectedJobs.add(action.payload);
    },

    disconnectFromJob: (state, action: PayloadAction<string>) => {
      state.connectedJobs.delete(action.payload);
    },

    addLiveEvent: (state, action: PayloadAction<TrainingProgressEvent>) => {
      // 限制事件数量，避免内存泄漏
      if (state.liveEvents.length > 1000) {
        state.liveEvents = state.liveEvents.slice(-500);
      }
      state.liveEvents.push(action.payload);

      // 更新相关任务状态
      const jobIndex = state.jobsList.findIndex(
        job => job.jobId === action.payload.jobId
      );
      if (jobIndex !== -1) {
        state.jobsList[jobIndex] = {
          ...state.jobsList[jobIndex],
          progress: action.payload.data as TrainingProgress,
          updatedAt: action.payload.timestamp,
        };
      }

      // 如果是当前任务，也更新当前任务
      if (state.currentJob?.jobId === action.payload.jobId) {
        state.currentJob = {
          ...state.currentJob,
          progress: action.payload.data as TrainingProgress,
          updatedAt: action.payload.timestamp,
        };
      }
    },

    clearLiveEvents: (state) => {
      state.liveEvents = [];
    },

    // 更新本地任务状态（不触发API调用）
    updateLocalJobStatus: (
      state,
      action: PayloadAction<{ jobId: string; status: string; errorMessage?: string }>
    ) => {
      const { jobId, status, errorMessage } = action.payload;

      // 更新列表中的任务
      const jobIndex = state.jobsList.findIndex(job => job.jobId === jobId);
      if (jobIndex !== -1) {
        state.jobsList[jobIndex].status = status;
        if (errorMessage) {
          state.jobsList[jobIndex].errorMessage = errorMessage;
        }
      }

      // 更新当前任务
      if (state.currentJob?.jobId === jobId) {
        state.currentJob.status = status;
        if (errorMessage) {
          state.currentJob.errorMessage = errorMessage;
        }
      }
    },
  },

  extraReducers: (builder) => {
    // 创建训练任务
    builder
      .addCase(createTrainingJob.pending, (state) => {
        state.createJobLoading = true;
        state.createJobError = null;
      })
      .addCase(createTrainingJob.fulfilled, (state, action) => {
        state.createJobLoading = false;
        // 将新任务添加到列表开头
        if (action.payload.success && state.jobsList) {
          const newJob = {
            ...action.payload,
            // 转换为TrainingJobDetails格式
            jobName: action.payload.jobName || '',
            status: action.payload.status,
            progress: {
              currentEpoch: 0,
              currentStep: 0,
              totalSteps: 0,
              timestamp: action.payload.timestamp,
              metrics: {},
            },
            modelConfiguration: {} as any,
            resourceAllocation: {} as any,
            createdAt: action.payload.createdAt,
            updatedAt: action.payload.timestamp,
            logs: [],
          } as TrainingJobDetails;

          state.jobsList = [newJob, ...state.jobsList];
          state.totalJobs += 1;
        }
      })
      .addCase(createTrainingJob.rejected, (state, action) => {
        state.createJobLoading = false;
        state.createJobError = action.payload as string;
      });

    // 获取训练任务详情
    builder
      .addCase(fetchTrainingJob.pending, (state) => {
        state.currentJobLoading = true;
        state.currentJobError = null;
      })
      .addCase(fetchTrainingJob.fulfilled, (state, action) => {
        state.currentJobLoading = false;
        if (action.payload.success) {
          state.currentJob = action.payload;
        }
      })
      .addCase(fetchTrainingJob.rejected, (state, action) => {
        state.currentJobLoading = false;
        state.currentJobError = action.payload as string;
      });

    // 获取训练任务列表
    builder
      .addCase(fetchTrainingJobs.pending, (state) => {
        state.jobsListLoading = true;
        state.jobsListError = null;
      })
      .addCase(fetchTrainingJobs.fulfilled, (state, action) => {
        state.jobsListLoading = false;
        if (action.payload.success) {
          state.jobsList = action.payload.jobs;
          state.currentPage = action.payload.page;
          state.totalPages = action.payload.total_pages;
          state.totalJobs = action.payload.total;
        }
      })
      .addCase(fetchTrainingJobs.rejected, (state, action) => {
        state.jobsListLoading = false;
        state.jobsListError = action.payload as string;
      });

    // 控制训练任务
    builder
      .addCase(controlTrainingJob.pending, (state, action) => {
        const jobId = action.meta.arg.jobId;
        state.controlJobLoading[jobId] = true;
        delete state.controlJobError[jobId];
      })
      .addCase(controlTrainingJob.fulfilled, (state, action) => {
        const jobId = action.meta.arg.jobId;
        state.controlJobLoading[jobId] = false;

        if (action.payload.success) {
          // 更新任务状态
          const jobIndex = state.jobsList.findIndex(job => job.jobId === jobId);
          if (jobIndex !== -1) {
            state.jobsList[jobIndex].status = action.payload.newStatus;
            state.jobsList[jobIndex].updatedAt = action.payload.timestamp;
          }

          // 更新当前任务
          if (state.currentJob?.jobId === jobId) {
            state.currentJob.status = action.payload.newStatus;
            state.currentJob.updatedAt = action.payload.timestamp;
          }
        }
      })
      .addCase(controlTrainingJob.rejected, (state, action) => {
        const jobId = action.meta.arg.jobId;
        state.controlJobLoading[jobId] = false;
        state.controlJobError[jobId] = action.payload as string;
      });

    // 删除训练任务
    builder
      .addCase(deleteTrainingJob.pending, (state, action) => {
        const jobId = action.meta.arg.jobId;
        state.deleteJobLoading[jobId] = true;
        delete state.deleteJobError[jobId];
      })
      .addCase(deleteTrainingJob.fulfilled, (state, action) => {
        const jobId = action.meta.arg.jobId;
        state.deleteJobLoading[jobId] = false;

        // 从列表中移除
        state.jobsList = state.jobsList.filter(job => job.jobId !== jobId);
        state.totalJobs -= 1;

        // 如果是当前任务，清空当前任务
        if (state.currentJob?.jobId === jobId) {
          state.currentJob = null;
        }
      })
      .addCase(deleteTrainingJob.rejected, (state, action) => {
        const jobId = action.meta.arg.jobId;
        state.deleteJobLoading[jobId] = false;
        state.deleteJobError[jobId] = action.payload as string;
      });
  },
});

// 导出操作和选择器
export const {
  clearErrors,
  setStatusFilter,
  setCurrentPage,
  connectToJob,
  disconnectFromJob,
  addLiveEvent,
  clearLiveEvents,
  updateLocalJobStatus,
} = trainingSlice.actions;

// 选择器
export const selectTrainingState = (state: { training: TrainingState }) => state.training;

export const selectCurrentJob = (state: { training: TrainingState }) =>
  state.training.currentJob;

export const selectJobsList = (state: { training: TrainingState }) =>
  state.training.jobsList;

export const selectJobsListLoading = (state: { training: TrainingState }) =>
  state.training.jobsListLoading;

export const selectJobsListError = (state: { training: TrainingState }) =>
  state.training.jobsListError;

export const selectCreateJobLoading = (state: { training: TrainingState }) =>
  state.training.createJobLoading;

export const selectCreateJobError = (state: { training: TrainingState }) =>
  state.training.createJobError;

export const selectControlJobLoading = (jobId: string) => (state: { training: TrainingState }) =>
  state.training.controlJobLoading[jobId] || false;

export const selectControlJobError = (jobId: string) => (state: { training: TrainingState }) =>
  state.training.controlJobError[jobId];

export const selectDeleteJobLoading = (jobId: string) => (state: { training: TrainingState }) =>
  state.training.deleteJobLoading[jobId] || false;

export const selectDeleteJobError = (jobId: string) => (state: { training: TrainingState }) =>
  state.training.deleteJobError[jobId];

export const selectLiveEvents = (state: { training: TrainingState }) =>
  state.training.liveEvents;

export const selectConnectedJobs = (state: { training: TrainingState }) =>
  state.training.connectedJobs;

export const selectJobsByStatus = (status?: string) => (state: { training: TrainingState }) => {
  if (!status) return state.training.jobsList;
  return state.training.jobsList.filter(job => job.status === status);
};

export const selectJobById = (jobId: string) => (state: { training: TrainingState }) =>
  state.training.jobsList.find(job => job.jobId === jobId);

export const selectRunningJobs = (state: { training: TrainingState }) =>
  state.training.jobsList.filter(job => job.status === 'RUNNING');

export const selectFailedJobs = (state: { training: TrainingState }) =>
  state.training.jobsList.filter(job => job.status === 'FAILED');

export const selectCompletedJobs = (state: { training: TrainingState }) =>
  state.training.jobsList.filter(job => job.status === 'COMPLETED');

export default trainingSlice.reducer;