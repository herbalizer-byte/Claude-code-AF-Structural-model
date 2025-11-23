import { useEffect, useRef, useState, useCallback } from 'react';
import { WS_BASE_URL, WS_ENDPOINTS } from '@/config/api';
import { HumanTask, WebSocketMessage } from '@/types/humanTask';

interface UseApprovalWebSocketOptions {
  onTaskCreated?: (task: HumanTask) => void;
  onTaskUpdated?: (task: HumanTask) => void;
  onTaskDeleted?: (task: HumanTask) => void;
  reconnectInterval?: number;
  maxReconnectAttempts?: number;
}

interface UseApprovalWebSocketReturn {
  isConnected: boolean;
  error: string | null;
  reconnect: () => void;
}

export const useApprovalWebSocket = ({
  onTaskCreated,
  onTaskUpdated,
  onTaskDeleted,
  reconnectInterval = 3000,
  maxReconnectAttempts = 5,
}: UseApprovalWebSocketOptions = {}): UseApprovalWebSocketReturn => {
  const [isConnected, setIsConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const reconnectAttemptsRef = useRef(0);
  const shouldReconnectRef = useRef(true);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return;
    }

    try {
      const wsUrl = `${WS_BASE_URL}${WS_ENDPOINTS.HUMANTASK_UPDATES}`;
      const ws = new WebSocket(wsUrl);

      ws.onopen = () => {
        console.log('WebSocket connected');
        setIsConnected(true);
        setError(null);
        reconnectAttemptsRef.current = 0;
      };

      ws.onmessage = (event) => {
        try {
          const message: WebSocketMessage = JSON.parse(event.data);

          switch (message.type) {
            case 'task_created':
              onTaskCreated?.(message.task);
              break;
            case 'task_updated':
              onTaskUpdated?.(message.task);
              break;
            case 'task_deleted':
              onTaskDeleted?.(message.task);
              break;
            default:
              console.warn('Unknown message type:', message.type);
          }
        } catch (err) {
          console.error('Error parsing WebSocket message:', err);
          setError('Failed to parse message');
        }
      };

      ws.onerror = (event) => {
        console.error('WebSocket error:', event);
        setError('WebSocket connection error');
      };

      ws.onclose = () => {
        console.log('WebSocket closed');
        setIsConnected(false);
        wsRef.current = null;

        if (
          shouldReconnectRef.current &&
          reconnectAttemptsRef.current < maxReconnectAttempts
        ) {
          reconnectAttemptsRef.current += 1;
          const delay = reconnectInterval * reconnectAttemptsRef.current;

          console.log(
            `Attempting to reconnect (${reconnectAttemptsRef.current}/${maxReconnectAttempts}) in ${delay}ms`
          );

          reconnectTimeoutRef.current = setTimeout(() => {
            connect();
          }, delay);
        } else if (reconnectAttemptsRef.current >= maxReconnectAttempts) {
          setError('Max reconnection attempts reached');
        }
      };

      wsRef.current = ws;
    } catch (err) {
      console.error('Error creating WebSocket:', err);
      setError('Failed to create WebSocket connection');
    }
  }, [
    onTaskCreated,
    onTaskUpdated,
    onTaskDeleted,
    reconnectInterval,
    maxReconnectAttempts,
  ]);

  const disconnect = useCallback(() => {
    shouldReconnectRef.current = false;

    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }

    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }

    setIsConnected(false);
  }, []);

  const reconnect = useCallback(() => {
    disconnect();
    shouldReconnectRef.current = true;
    reconnectAttemptsRef.current = 0;
    setError(null);
    connect();
  }, [connect, disconnect]);

  useEffect(() => {
    connect();

    return () => {
      disconnect();
    };
  }, [connect, disconnect]);

  return {
    isConnected,
    error,
    reconnect,
  };
};
