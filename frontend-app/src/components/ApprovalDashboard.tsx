import { useState, useEffect, useCallback } from 'react';
import { HumanTask } from '@/types/humanTask';
import { approvalService } from '@/services/approvalService';
import { useApprovalWebSocket } from '@/hooks/useApprovalWebSocket';
import { TaskCard } from './TaskCard';

type FilterOption = 'all' | 'pending' | 'approved' | 'denied' | 'deferred';

export const ApprovalDashboard: React.FC = () => {
  const [tasks, setTasks] = useState<HumanTask[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<FilterOption>('pending');
  const [selectedTaskIndex, setSelectedTaskIndex] = useState(0);

  const loadTasks = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const pendingTasks = await approvalService.getPendingTasks();
      setTasks(pendingTasks);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load tasks');
    } finally {
      setIsLoading(false);
    }
  }, []);

  const handleTaskCreated = useCallback((task: HumanTask) => {
    setTasks((prev) => [task, ...prev]);
  }, []);

  const handleTaskUpdated = useCallback((updatedTask: HumanTask) => {
    setTasks((prev) =>
      prev.map((task) => (task.id === updatedTask.id ? updatedTask : task))
    );
  }, []);

  const handleTaskDeleted = useCallback((deletedTask: HumanTask) => {
    setTasks((prev) => prev.filter((task) => task.id !== deletedTask.id));
  }, []);

  const { isConnected, error: wsError, reconnect } = useApprovalWebSocket({
    onTaskCreated: handleTaskCreated,
    onTaskUpdated: handleTaskUpdated,
    onTaskDeleted: handleTaskDeleted,
  });

  useEffect(() => {
    loadTasks();
  }, [loadTasks]);

  const handleApprove = async (taskId: string) => {
    await approvalService.approveTask(taskId);
  };

  const handleDeny = async (taskId: string) => {
    await approvalService.denyTask(taskId);
  };

  const handleDefer = async (taskId: string) => {
    await approvalService.deferTask(taskId);
  };

  const filteredTasks = tasks.filter((task) => {
    if (filter === 'all') return true;
    return task.status === filter;
  });

  const tasksByRisk = {
    high: filteredTasks.filter((t) => t.riskLevel === 'high'),
    medium: filteredTasks.filter((t) => t.riskLevel === 'medium'),
    low: filteredTasks.filter((t) => t.riskLevel === 'low'),
  };

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) {
        return;
      }

      const currentTasks = filteredTasks;
      if (currentTasks.length === 0) return;

      switch (e.key.toLowerCase()) {
        case 'arrowdown':
        case 'j':
          e.preventDefault();
          setSelectedTaskIndex((prev) =>
            prev < currentTasks.length - 1 ? prev + 1 : prev
          );
          break;
        case 'arrowup':
        case 'k':
          e.preventDefault();
          setSelectedTaskIndex((prev) => (prev > 0 ? prev - 1 : prev));
          break;
        case 'a':
          e.preventDefault();
          if (currentTasks[selectedTaskIndex]?.status === 'pending') {
            handleApprove(currentTasks[selectedTaskIndex].id);
          }
          break;
        case 'd':
          e.preventDefault();
          if (currentTasks[selectedTaskIndex]?.status === 'pending') {
            handleDeny(currentTasks[selectedTaskIndex].id);
          }
          break;
        case 's':
          e.preventDefault();
          if (currentTasks[selectedTaskIndex]?.status === 'pending') {
            handleDefer(currentTasks[selectedTaskIndex].id);
          }
          break;
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [filteredTasks, selectedTaskIndex]);

  useEffect(() => {
    if (selectedTaskIndex >= filteredTasks.length && filteredTasks.length > 0) {
      setSelectedTaskIndex(filteredTasks.length - 1);
    }
  }, [filteredTasks.length, selectedTaskIndex]);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h1 className="text-2xl sm:text-3xl font-bold text-gray-900">
                Approval Dashboard
              </h1>
              <p className="text-sm text-gray-500 mt-1">
                WENDI HumanTask Safety Gates
              </p>
            </div>
            <div className="flex items-center gap-3">
              <div
                className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium ${
                  isConnected
                    ? 'bg-green-100 text-green-800'
                    : 'bg-red-100 text-red-800'
                }`}
              >
                <span
                  className={`w-2 h-2 rounded-full ${
                    isConnected ? 'bg-green-500' : 'bg-red-500'
                  }`}
                />
                {isConnected ? 'Live' : 'Disconnected'}
              </div>
              {!isConnected && wsError && (
                <button
                  onClick={reconnect}
                  className="px-3 py-1.5 text-xs font-medium text-blue-700 bg-blue-50 rounded-md hover:bg-blue-100"
                >
                  Reconnect
                </button>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {/* Filters */}
        <div className="bg-white rounded-lg shadow-sm p-4 mb-6">
          <div className="flex flex-wrap gap-2">
            {(['all', 'pending', 'approved', 'denied', 'deferred'] as FilterOption[]).map(
              (option) => (
                <button
                  key={option}
                  onClick={() => {
                    setFilter(option);
                    setSelectedTaskIndex(0);
                  }}
                  className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                    filter === option
                      ? 'bg-blue-600 text-white'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                >
                  {option.charAt(0).toUpperCase() + option.slice(1)}
                  {option === 'pending' && (
                    <span className="ml-2 px-2 py-0.5 bg-white bg-opacity-30 rounded-full text-xs">
                      {tasks.filter((t) => t.status === 'pending').length}
                    </span>
                  )}
                </button>
              )
            )}
          </div>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
          <div className="bg-white rounded-lg shadow-sm p-4">
            <div className="text-sm text-gray-500">High Risk</div>
            <div className="text-2xl font-bold text-red-600 mt-1">
              {tasksByRisk.high.length}
            </div>
          </div>
          <div className="bg-white rounded-lg shadow-sm p-4">
            <div className="text-sm text-gray-500">Medium Risk</div>
            <div className="text-2xl font-bold text-yellow-600 mt-1">
              {tasksByRisk.medium.length}
            </div>
          </div>
          <div className="bg-white rounded-lg shadow-sm p-4">
            <div className="text-sm text-gray-500">Low Risk</div>
            <div className="text-2xl font-bold text-green-600 mt-1">
              {tasksByRisk.low.length}
            </div>
          </div>
        </div>

        {/* Keyboard Shortcuts Help */}
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 mb-6">
          <div className="text-xs text-blue-900">
            <strong>Keyboard shortcuts:</strong> ↑↓ or J/K to navigate • A to approve • D
            to deny • S to defer
          </div>
        </div>

        {/* Error Display */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-6">
            <div className="flex items-start gap-3">
              <div className="text-red-700 flex-1">
                <strong className="font-medium">Error:</strong> {error}
              </div>
              <button
                onClick={loadTasks}
                className="text-sm text-red-700 hover:text-red-900 font-medium"
              >
                Retry
              </button>
            </div>
          </div>
        )}

        {/* Loading State */}
        {isLoading && (
          <div className="text-center py-12">
            <div className="inline-block w-8 h-8 border-4 border-blue-600 border-t-transparent rounded-full animate-spin" />
            <p className="mt-4 text-gray-600">Loading tasks...</p>
          </div>
        )}

        {/* Empty State */}
        {!isLoading && filteredTasks.length === 0 && (
          <div className="text-center py-12 bg-white rounded-lg shadow-sm">
            <svg
              className="mx-auto h-12 w-12 text-gray-400"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
            <h3 className="mt-4 text-lg font-medium text-gray-900">
              No {filter !== 'all' ? filter : ''} tasks
            </h3>
            <p className="mt-2 text-sm text-gray-500">
              {filter === 'pending'
                ? "You're all caught up! No pending approvals at the moment."
                : `No ${filter} tasks found.`}
            </p>
          </div>
        )}

        {/* Task List */}
        {!isLoading && filteredTasks.length > 0 && (
          <div className="space-y-4">
            {filteredTasks.map((task, index) => (
              <TaskCard
                key={task.id}
                task={task}
                onApprove={handleApprove}
                onDeny={handleDeny}
                onDefer={handleDefer}
                isSelected={index === selectedTaskIndex}
              />
            ))}
          </div>
        )}
      </main>
    </div>
  );
};
