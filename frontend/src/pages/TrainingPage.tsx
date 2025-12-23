// 训练页面组件
/**
 * MS-SWIFT 训练平台训练页面
 * 提供训练任务的创建、监控、管理功能
 */

'use client';
// 仅客户端渲染，避免 SSR 对 antd/rc 依赖的 ESM 加载问题
export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';
export const revalidate = 0;

import React, { useState, useEffect, useCallback } from 'react';
import {
  Card,
  Button,
  Form,
  Select,
  InputNumber,
  Input,
  Switch,
  Space,
  Table,
  Tag,
  Modal,
  Progress,
  Statistic,
  Row,
  Col,
  Alert,
  Tabs,
  Badge,
  Tooltip,
  message
} from 'antd';
import {
  PlayCircleOutlined,
  PauseCircleOutlined,
  StopOutlined,
  DeleteOutlined,
  EyeOutlined,
  SettingOutlined,
  ReloadOutlined,
  PlusOutlined
} from '@ant-design/icons';
import { useDispatch, useSelector } from 'react-redux';

import type {
  TrainingJobDetails,
  TrainingParameters,
  TrainingStatus,
  ModelInfo,
  DatasetInfo
} from '@/types/api';

import {
  TrainingApiService,
  ModelApiService,
  wsManager
} from '@/services/api';

import {
  createTrainingJob,
  fetchTrainingJobs,
  controlTrainingJob,
  deleteTrainingJob,
  selectJobsList,
  selectJobsListLoading,
  selectJobsListError,
  selectCreateJobLoading,
  selectControlJobLoading,
  selectDeleteJobLoading,
  addLiveEvent,
  clearLiveEvents,
  connectToJob,
  disconnectFromJob
} from '@/store/trainingSlice';

const { TabPane } = Tabs;

interface TrainingPageProps {}

const TrainingPage: React.FC<TrainingPageProps> = () => {
  // Redux状态
  const dispatch = useDispatch();
  const jobsList = useSelector(selectJobsList);
  const loading = useSelector(selectJobsListLoading);
  const error = useSelector(selectJobsListError);
  const createLoading = useSelector(selectCreateJobLoading);

  // 本地状态
  const [createModalVisible, setCreateModalVisible] = useState(false);
  const [selectedJob, setSelectedJob] = useState<TrainingJobDetails | null>(null);
  const [jobDetailVisible, setJobDetailVisible] = useState(false);
  const [availableModels, setAvailableModels] = useState<ModelInfo[]>([]);
  const [availableDatasets, setAvailableDatasets] = useState<DatasetInfo[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [activeTab, setActiveTab] = useState<string>('running');

  // 创建训练表单
  const [form] = Form.useForm();

  // 加载数据
  useEffect(() => {
    loadAvailableData();
    dispatch(fetchTrainingJobs({ page: 1, pageSize: 20 }));
  }, [dispatch]);

  // 加载可用模型和数据集
  const loadAvailableData = async () => {
    try {
      const [modelsResponse, datasetsResponse] = await Promise.all([
        ModelApiService.getAvailableModels(),
        ModelApiService.getAvailableDatasets()
      ]);

      setAvailableModels(modelsResponse.models);
      setAvailableDatasets(datasetsResponse.datasets);
    } catch (error) {
      message.error('加载可用数据失败');
    }
  };

  // 订阅WebSocket事件
  const subscribeToJobEvents = useCallback((jobId: string) => {
    const unsubscribe = TrainingApiService.subscribeToTrainingUpdates(
      jobId,
      (event) => {
        dispatch(addLiveEvent(event));
      },
      (error) => {
        console.error(`WebSocket error for job ${jobId}:`, error);
      },
      () => {
        dispatch(disconnectFromJob(jobId));
      }
    );

    dispatch(connectToJob(jobId));
    return unsubscribe;
  }, [dispatch]);

  // 订阅运行中任务的实时事件
  useEffect(() => {
    const subscriptions: (() => void)[] = [];

    jobsList.forEach(job => {
      if (job.status === 'RUNNING') {
        const unsubscribe = subscribeToJobEvents(job.jobId);
        subscriptions.push(unsubscribe);
      }
    });

    return () => {
      subscriptions.forEach(unsubscribe => unsubscribe());
      dispatch(clearLiveEvents());
    };
  }, [jobsList, subscribeToJobEvents, dispatch]);

  // 创建训练任务
  const handleCreateTraining = async (values: any) => {
    try {
      const response = await dispatch(createTrainingJob(values));
      if (response.meta.requestStatus === 'fulfilled') {
        message.success('训练任务创建成功');
        setCreateModalVisible(false);
        form.resetFields();
        dispatch(fetchTrainingJobs({ page: 1, pageSize: 20 }));

        // 订阅新任务的实时更新
        const jobId = response.payload.jobId;
        subscribeToJobEvents(jobId);
      } else {
        message.error('训练任务创建失败');
      }
    } catch (error) {
      message.error('训练任务创建失败');
    }
  };

  // 控制训练任务
  const handleControlJob = async (jobId: string, action: string) => {
    try {
      await dispatch(controlTrainingJob({
        jobId,
        request: {
          action,
          reason: '',
          force: false
        }
      }));
      message.success(`任务${action}成功`);
    } catch (error) {
      message.error(`任务${action}失败`);
    }
  };

  // 删除训练任务
  const handleDeleteJob = async (jobId: string, force: boolean = false) => {
    Modal.confirm({
      title: '确认删除',
      content: force
        ? '确定要强制删除这个训练任务吗？这将停止正在运行的训练。'
        : '确定要删除这个训练任务吗？',
      okText: '确定',
      cancelText: '取消',
      onOk: async () => {
        try {
          await dispatch(deleteTrainingJob({ jobId, force }));
          message.success('训练任务删除成功');
          dispatch(fetchTrainingJobs({ page: 1, pageSize: 20 }));
        } catch (error) {
          message.error('训练任务删除失败');
        }
      }
    });
  };

  // 查看任务详情
  const handleViewJob = (job: TrainingJobDetails) => {
    setSelectedJob(job);
    setJobDetailVisible(true);
  };

  // 状态标签
  const getStatusTag = (status: string) => {
    const statusConfig = {
      PENDING: { color: 'orange', text: '等待中' },
      RUNNING: { color: 'blue', text: '运行中' },
      PAUSED: { color: 'gold', text: '已暂停' },
      COMPLETED: { color: 'green', text: '已完成' },
      FAILED: { color: 'red', text: '失败' },
      STOPPED: { color: 'gray', text: '已停止' }
    };

    const config = statusConfig[status as keyof typeof statusConfig] || statusConfig.PENDING;
    return <Tag color={config.color}>{config.text}</Tag>;
  };

  // 进度条配置
  const getProgressConfig = (progress: any) => {
    const percent = progress.totalSteps > 0
      ? Math.round((progress.currentStep / progress.totalSteps) * 100)
      : 0;

    return {
      percent,
      status: 'active' as const,
      format: () => `${progress.currentStep}/${progress.totalSteps} steps`
    };
  };

  // 表格列定义
  const columns = [
    {
      title: '任务名称',
      dataIndex: 'jobName',
      key: 'jobName',
      render: (text: string, record: TrainingJobDetails) => (
        <div>
          <div style={{ fontWeight: 'bold' }}>{text || record.jobId}</div>
          <div style={{ fontSize: '12px', color: '#666' }}>
            {record.jobId}
          </div>
        </div>
      )
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => getStatusTag(status)
    },
    {
      title: '模型',
      dataIndex: ['modelConfiguration', 'modelName'],
      key: 'model'
    },
    {
      title: '进度',
      key: 'progress',
      render: (record: TrainingJobDetails) => (
        <div style={{ minWidth: '150px' }}>
          <Progress {...getProgressConfig(record.progress)} />
          <div style={{ fontSize: '12px', marginTop: '4px' }}>
            Epoch {record.progress.currentEpoch}
            {record.progress.trainingLoss &&
              ` | Loss: ${record.progress.trainingLoss.toFixed(4)}`
            }
          </div>
        </div>
      )
    },
    {
      title: '创建时间',
      dataIndex: 'createdAt',
      key: 'createdAt',
      render: (time: string) => new Date(time).toLocaleString()
    },
    {
      title: '操作',
      key: 'actions',
      render: (record: TrainingJobDetails) => (
        <Space>
          <Tooltip title="查看详情">
            <Button
              icon={<EyeOutlined />}
              onClick={() => handleViewJob(record)}
            />
          </Tooltip>

          {record.status === 'RUNNING' && (
            <Tooltip title="暂停">
              <Button
                icon={<PauseCircleOutlined />}
                onClick={() => handleControlJob(record.jobId, 'pause')}
                loading={useSelector(selectControlJobLoading(record.jobId))}
              />
            </Tooltip>
          )}

          {record.status === 'PAUSED' && (
            <Tooltip title="恢复">
              <Button
                icon={<PlayCircleOutlined />}
                onClick={() => handleControlJob(record.jobId, 'resume')}
                loading={useSelector(selectControlJobLoading(record.jobId))}
              />
            </Tooltip>
          )}

          {(record.status === 'RUNNING' || record.status === 'PAUSED') && (
            <Tooltip title="停止">
              <Button
                icon={<StopOutlined />}
                onClick={() => handleControlJob(record.jobId, 'stop')}
                loading={useSelector(selectControlJobLoading(record.jobId))}
                danger
              />
            </Tooltip>
          )}

          <Tooltip title="删除">
            <Button
              icon={<DeleteOutlined />}
              onClick={() => handleDeleteJob(record.jobId, record.status === 'RUNNING')}
              loading={useSelector(selectDeleteJobLoading(record.jobId))}
              danger
            />
          </Tooltip>
        </Space>
      )
    }
  ];

  // 过滤后的任务列表
  const filteredJobs = jobsList.filter(job => {
    if (statusFilter === 'all') return true;
    return job.status === statusFilter;
  });

  // 统计数据
  const statistics = {
    total: jobsList.length,
    running: jobsList.filter(job => job.status === 'RUNNING').length,
    completed: jobsList.filter(job => job.status === 'COMPLETED').length,
    failed: jobsList.filter(job => job.status === 'FAILED').length,
  };

  return (
    <div style={{ padding: '24px', background: '#f5f5f5', minHeight: '100vh' }}>
      {/* 页面标题 */}
      <div style={{
        background: '#fff',
        padding: '24px',
        marginBottom: '24px',
        borderRadius: '8px',
        boxShadow: '0 2px 8px rgba(0,0,0,0.1)'
      }}>
        <Row justify="space-between" align="middle">
          <Col>
            <h1 style={{ margin: 0, fontSize: '24px', fontWeight: 'bold' }}>
              量级大模型训练平台
            </h1>
            <p style={{ margin: '8px 0 0 0', color: '#666' }}>
              配置您的LLM模型、数据集和训练参数
            </p>
          </Col>
          <Col>
            <Space>
              <Button
                icon={<ReloadOutlined />}
                onClick={() => dispatch(fetchTrainingJobs({ page: 1, pageSize: 20 }))}
              >
                刷新
              </Button>
              <Button
                type="primary"
                icon={<PlusOutlined />}
                onClick={() => setCreateModalVisible(true)}
                loading={createLoading}
              >
                新建训练
              </Button>
            </Space>
          </Col>
        </Row>
      </div>

      {/* 统计卡片 */}
      <Row gutter={16} style={{ marginBottom: '24px' }}>
        <Col span={6}>
          <Card>
            <Statistic
              title="总任务数"
              value={statistics.total}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="运行中"
              value={statistics.running}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="已完成"
              value={statistics.completed}
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="失败"
              value={statistics.failed}
              valueStyle={{ color: '#f5222d' }}
            />
          </Card>
        </Col>
      </Row>

      {/* 训练任务列表 */}
      <Card
        title="训练任务"
        extra={
          <Select
            value={statusFilter}
            onChange={setStatusFilter}
            style={{ width: 120 }}
          >
            <Select.Option value="all">全部</Select.Option>
            <Select.Option value="RUNNING">运行中</Select.Option>
            <Select.Option value="COMPLETED">已完成</Select.Option>
            <Select.Option value="FAILED">失败</Select.Option>
          </Select>
        }
      >
        <Table
          columns={columns}
          dataSource={filteredJobs}
          rowKey="jobId"
          loading={loading}
          pagination={{
            pageSize: 20,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total, range) =>
              `第 ${range[0]}-${range[1]} 条，共 ${total} 条`
          }}
        />
      </Card>

      {/* 创建训练任务弹窗 */}
      <Modal
        title="新建训练任务"
        open={createModalVisible}
        onCancel={() => setCreateModalVisible(false)}
        footer={null}
        width={800}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleCreateTraining}
        >
          <Form.Item
            name="modelId"
            label="模型"
            rules={[{ required: true, message: '请选择模型' }]}
          >
            <Select placeholder="选择模型" showSearch>
              {availableModels.map(model => (
                <Select.Option key={model.modelId} value={model.modelId}>
                  {model.modelName} ({model.size})
                </Select.Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="datasetId"
            label="数据集"
            rules={[{ required: true, message: '请选择数据集' }]}
          >
            <Select placeholder="选择数据集" showSearch>
              {availableDatasets.map(dataset => (
                <Select.Option key={dataset.datasetId} value={dataset.datasetId}>
                  {dataset.datasetName} ({dataset.samples} samples)
                </Select.Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="jobName"
            label="任务名称"
          >
            <Input placeholder="输入任务名称（可选）" />
          </Form.Item>

          <Form.Item
            name="description"
            label="任务描述"
          >
            <Input.TextArea placeholder="输入任务描述（可选）" rows={3} />
          </Form.Item>

          <Form.Item label="训练参数">
            <Tabs defaultActiveKey="basic">
              <TabPane tab="基础参数" key="basic">
                <Row gutter={16}>
                  <Col span={12}>
                    <Form.Item
                      name={['trainingParameters', 'learningRate']}
                      label="学习率"
                      initialValue={5e-5}
                    >
                      <InputNumber
                        step={1e-5}
                        min={1e-6}
                        max={1.0}
                        style={{ width: '100%' }}
                      />
                    </Form.Item>
                  </Col>
                  <Col span={12}>
                    <Form.Item
                      name={['trainingParameters', 'batchSize']}
                      label="批大小"
                      initialValue={2}
                    >
                      <InputNumber
                        min={1}
                        max={256}
                        style={{ width: '100%' }}
                      />
                    </Form.Item>
                  </Col>
                </Row>

                <Row gutter={16}>
                  <Col span={12}>
                    <Form.Item
                      name={['trainingParameters', 'epochs']}
                      label="训练轮数"
                      initialValue={3}
                    >
                      <InputNumber
                        min={1}
                        max={1000}
                        style={{ width: '100%' }}
                      />
                    </Form.Item>
                  </Col>
                  <Col span={12}>
                    <Form.Item
                      name={['trainingParameters', 'maxSequenceLength']}
                      label="最大序列长度"
                      initialValue={2048}
                    >
                      <InputNumber
                        min={1}
                        max={32768}
                        style={{ width: '100%' }}
                      />
                    </Form.Item>
                  </Col>
                </Row>
              </TabPane>

              <TabPane tab="高级参数" key="advanced">
                <Row gutter={16}>
                  <Col span={12}>
                    <Form.Item
                      name={['trainingParameters', 'tunerType']}
                      label="微调方法"
                      initialValue="lora"
                    >
                      <Select>
                        <Select.Option value="full">全量微调</Select.Option>
                        <Select.Option value="lora">LoRA</Select.Option>
                        <Select.Option value="qlora">QLoRA</Select.Option>
                        <Select.Option value="dora">DoRA</Select.Option>
                      </Select>
                    </Form.Item>
                  </Col>
                  <Col span={12}>
                    <Form.Item
                      name={['trainingParameters', 'optimizerType']}
                      label="优化器"
                      initialValue="adamw"
                    >
                      <Select>
                        <Select.Option value="adamw">AdamW</Select.Option>
                        <Select.Option value="adam">Adam</Select.Option>
                        <Select.Option value="sgd">SGD</Select.Option>
                      </Select>
                    </Form.Item>
                  </Col>
                </Row>

                <Row gutter={16}>
                  <Col span={12}>
                    <Form.Item
                      name={['trainingParameters', 'distributed']}
                      label="分布式训练"
                      initialValue={false}
                      valuePropName="checked"
                    >
                      <Switch />
                    </Form.Item>
                  </Col>
                  <Col span={12}>
                    <Form.Item
                      name={['trainingParameters', 'gradientAccumulationSteps']}
                      label="梯度累积步数"
                      initialValue={1}
                    >
                      <InputNumber
                        min={1}
                        max={128}
                        style={{ width: '100%' }}
                      />
                    </Form.Item>
                  </Col>
                </Row>
              </TabPane>
            </Tabs>
          </Form.Item>

          <Form.Item style={{ textAlign: 'right', marginTop: '24px' }}>
            <Space>
              <Button onClick={() => setCreateModalVisible(false)}>
                取消
              </Button>
              <Button type="primary" htmlType="submit" loading={createLoading}>
                开始训练
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>

      {/* 任务详情弹窗 */}
      <Modal
        title="训练任务详情"
        open={jobDetailVisible}
        onCancel={() => setJobDetailVisible(false)}
        footer={null}
        width={1000}
      >
        {selectedJob && (
          <div>
            {/* 基本信息 */}
            <Row gutter={16} style={{ marginBottom: '24px' }}>
              <Col span={12}>
                <Card title="基本信息" size="small">
                  <p><strong>任务ID:</strong> {selectedJob.jobId}</p>
                  <p><strong>任务名称:</strong> {selectedJob.jobName}</p>
                  <p><strong>状态:</strong> {getStatusTag(selectedJob.status)}</p>
                  <p><strong>创建时间:</strong> {new Date(selectedJob.createdAt).toLocaleString()}</p>
                  {selectedJob.startedAt && (
                    <p><strong>开始时间:</strong> {new Date(selectedJob.startedAt).toLocaleString()}</p>
                  )}
                  {selectedJob.completedAt && (
                    <p><strong>完成时间:</strong> {new Date(selectedJob.completedAt).toLocaleString()}</p>
                  )}
                </Card>
              </Col>
              <Col span={12}>
                <Card title="训练进度" size="small">
                  <Progress {...getProgressConfig(selectedJob.progress)} />
                  <Row style={{ marginTop: '16px' }}>
                    <Col span={12}>
                      <p><strong>当前轮次:</strong> {selectedJob.progress.currentEpoch}</p>
                      <p><strong>当前步数:</strong> {selectedJob.progress.currentStep}</p>
                    </Col>
                    <Col span={12}>
                      {selectedJob.progress.trainingLoss && (
                        <p><strong>训练损失:</strong> {selectedJob.progress.trainingLoss.toFixed(4)}</p>
                      )}
                      {selectedJob.progress.validationLoss && (
                        <p><strong>验证损失:</strong> {selectedJob.progress.validationLoss.toFixed(4)}</p>
                      )}
                    </Col>
                  </Row>
                </Card>
              </Col>
            </Row>

            {/* 日志 */}
            <Card title="训练日志" size="small">
              <div style={{
                height: '300px',
                overflow: 'auto',
                background: '#000',
                color: '#0f0',
                padding: '12px',
                fontFamily: 'monospace',
                fontSize: '12px',
                lineHeight: '1.4'
              }}>
                {selectedJob.logs.map((log, index) => (
                  <div key={index}>{log}</div>
                ))}
              </div>
            </Card>
          </div>
        )}
      </Modal>

      {/* 错误提示 */}
      {error && (
        <Alert
          message="加载失败"
          description={error}
          type="error"
          showIcon
          closable
          style={{ marginBottom: '24px' }}
        />
      )}
    </div>
  );
};

export default TrainingPage;
