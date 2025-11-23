export type TaskCategory =
  | 'financial'
  | 'credentials'
  | 'IP'
  | 'research_data'
  | 'external_comms'
  | 'calendar'
  | 'critical_documents';

export type RiskLevel = 'low' | 'medium' | 'high';

export type TaskStatus = 'pending' | 'approved' | 'denied' | 'deferred';

export interface HumanTask {
  id: string;
  category: TaskCategory;
  description: string;
  riskLevel: RiskLevel;
  createdAt: string;
  status: TaskStatus;
  auditHash?: string;
  metadata?: Record<string, any>;
}

export interface TaskAction {
  taskId: string;
  action: 'approve' | 'deny' | 'defer';
  reason?: string;
  deferUntil?: string;
}

export interface WebSocketMessage {
  type: 'task_created' | 'task_updated' | 'task_deleted';
  task: HumanTask;
  timestamp: string;
}
