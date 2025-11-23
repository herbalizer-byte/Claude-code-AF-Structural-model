import { API_BASE_URL, API_ENDPOINTS } from '@/config/api';
import { HumanTask } from '@/types/humanTask';

class ApprovalService {
  private async fetchWithError(url: string, options?: RequestInit): Promise<Response> {
    try {
      const response = await fetch(url, {
        ...options,
        headers: {
          'Content-Type': 'application/json',
          ...options?.headers,
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.message || `Request failed with status ${response.status}`);
      }

      return response;
    } catch (error) {
      if (error instanceof Error) {
        throw error;
      }
      throw new Error('Network request failed');
    }
  }

  async getPendingTasks(): Promise<HumanTask[]> {
    const url = `${API_BASE_URL}${API_ENDPOINTS.HUMANTASK_PENDING}`;
    const response = await this.fetchWithError(url);
    const data = await response.json();
    return data.tasks || data;
  }

  async approveTask(taskId: string, reason?: string): Promise<HumanTask> {
    const url = `${API_BASE_URL}${API_ENDPOINTS.HUMANTASK_APPROVE(taskId)}`;
    const response = await this.fetchWithError(url, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    });
    return response.json();
  }

  async denyTask(taskId: string, reason?: string): Promise<HumanTask> {
    const url = `${API_BASE_URL}${API_ENDPOINTS.HUMANTASK_DENY(taskId)}`;
    const response = await this.fetchWithError(url, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    });
    return response.json();
  }

  async deferTask(taskId: string, deferUntil?: string, reason?: string): Promise<HumanTask> {
    const url = `${API_BASE_URL}${API_ENDPOINTS.HUMANTASK_DEFER(taskId)}`;
    const response = await this.fetchWithError(url, {
      method: 'POST',
      body: JSON.stringify({ deferUntil, reason }),
    });
    return response.json();
  }
}

export const approvalService = new ApprovalService();
