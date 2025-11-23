import { useState } from 'react';
import { HumanTask, RiskLevel } from '@/types/humanTask';
import { formatTimestamp, getCategoryLabel, truncateHash } from '@/utils/formatters';

interface TaskCardProps {
  task: HumanTask;
  onApprove: (taskId: string) => Promise<void>;
  onDeny: (taskId: string) => Promise<void>;
  onDefer: (taskId: string) => Promise<void>;
  isSelected?: boolean;
}

const riskStyles: Record<RiskLevel, string> = {
  low: 'bg-risk-low',
  medium: 'bg-risk-medium',
  high: 'bg-risk-high',
};

const riskLabels: Record<RiskLevel, string> = {
  low: 'Low Risk',
  medium: 'Medium Risk',
  high: 'High Risk',
};

export const TaskCard: React.FC<TaskCardProps> = ({
  task,
  onApprove,
  onDeny,
  onDefer,
  isSelected = false,
}) => {
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleAction = async (action: () => Promise<void>) => {
    setIsProcessing(true);
    setError(null);
    try {
      await action();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Action failed');
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div
      className={`
        bg-white rounded-lg shadow-md p-4 sm:p-6 border-2 transition-all
        ${isSelected ? 'border-blue-500 ring-2 ring-blue-200' : 'border-transparent hover:border-gray-200'}
        ${isProcessing ? 'opacity-60' : ''}
      `}
    >
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div className="flex-1 min-w-0">
          {/* Header */}
          <div className="flex flex-wrap items-center gap-2 mb-3">
            <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-medium bg-gray-100 text-gray-800">
              {getCategoryLabel(task.category)}
            </span>
            <span
              className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-medium text-white ${
                riskStyles[task.riskLevel]
              }`}
            >
              {riskLabels[task.riskLevel]}
            </span>
            <span className="text-xs text-gray-500">
              {formatTimestamp(task.createdAt)}
            </span>
          </div>

          {/* Description */}
          <p className="text-gray-900 text-sm sm:text-base mb-3 break-words">
            {task.description}
          </p>

          {/* Audit Hash */}
          {task.auditHash && (
            <div className="text-xs text-gray-500 font-mono">
              Audit: {truncateHash(task.auditHash, 12)}
            </div>
          )}

          {/* Error Message */}
          {error && (
            <div className="mt-3 p-2 bg-red-50 border border-red-200 rounded text-xs text-red-700">
              {error}
            </div>
          )}
        </div>

        {/* Actions */}
        {task.status === 'pending' && (
          <div className="flex flex-row sm:flex-col gap-2 justify-end">
            <button
              onClick={() => handleAction(() => onApprove(task.id))}
              disabled={isProcessing}
              className="flex-1 sm:flex-none px-4 py-2 bg-green-600 text-white text-sm font-medium rounded-md hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-green-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              title="Approve (A)"
            >
              Approve
            </button>
            <button
              onClick={() => handleAction(() => onDeny(task.id))}
              disabled={isProcessing}
              className="flex-1 sm:flex-none px-4 py-2 bg-red-600 text-white text-sm font-medium rounded-md hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-red-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              title="Deny (D)"
            >
              Deny
            </button>
            <button
              onClick={() => handleAction(() => onDefer(task.id))}
              disabled={isProcessing}
              className="flex-1 sm:flex-none px-4 py-2 bg-gray-600 text-white text-sm font-medium rounded-md hover:bg-gray-700 focus:outline-none focus:ring-2 focus:ring-gray-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              title="Defer (S)"
            >
              Defer
            </button>
          </div>
        )}

        {/* Status Badge for Non-Pending Tasks */}
        {task.status !== 'pending' && (
          <div className="flex items-center">
            <span
              className={`px-3 py-1 rounded-full text-xs font-medium ${
                task.status === 'approved'
                  ? 'bg-green-100 text-green-800'
                  : task.status === 'denied'
                  ? 'bg-red-100 text-red-800'
                  : 'bg-gray-100 text-gray-800'
              }`}
            >
              {task.status.charAt(0).toUpperCase() + task.status.slice(1)}
            </span>
          </div>
        )}
      </div>
    </div>
  );
};
