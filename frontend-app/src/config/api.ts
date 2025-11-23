const getApiUrl = (): string => {
  return import.meta.env.VITE_API_URL || 'http://localhost:8000';
};

const getWsUrl = (): string => {
  return import.meta.env.VITE_WS_URL || 'ws://localhost:8000';
};

export const API_BASE_URL = getApiUrl();
export const WS_BASE_URL = getWsUrl();

export const API_ENDPOINTS = {
  HUMANTASK_PENDING: '/api/humantask/pending',
  HUMANTASK_APPROVE: (id: string) => `/api/humantask/${id}/approve`,
  HUMANTASK_DENY: (id: string) => `/api/humantask/${id}/deny`,
  HUMANTASK_DEFER: (id: string) => `/api/humantask/${id}/defer`,
};

export const WS_ENDPOINTS = {
  HUMANTASK_UPDATES: '/ws/humantask/updates',
};
