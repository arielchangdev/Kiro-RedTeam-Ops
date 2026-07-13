/**
 * React hook for WebSocket functionality.
 * Provides easy integration of WebSocket features in React components.
 */

import { useEffect, useState, useCallback, useRef } from 'react';
import { websocketService, WebSocketMessage, MessageHandler } from '../services/websocket';

export interface UseWebSocketOptions {
  autoConnect?: boolean;
  token?: string;
}

export interface WebSocketState {
  isConnected: boolean;
  isConnecting: boolean;
  error: string | null;
  lastMessage: WebSocketMessage | null;
}

export function useWebSocket(options: UseWebSocketOptions = {}) {
  const { autoConnect = true, token } = options;
  
  const [state, setState] = useState<WebSocketState>({
    isConnected: false,
    isConnecting: false,
    error: null,
    lastMessage: null
  });

  const handlersRef = useRef<Map<string, MessageHandler>>(new Map());

  /**
   * Connect to WebSocket
   */
  const connect = useCallback(async (authToken?: string) => {
    const tokenToUse = authToken || token;
    if (!tokenToUse) {
      setState(prev => ({ ...prev, error: 'No authentication token provided' }));
      return;
    }

    setState(prev => ({ ...prev, isConnecting: true, error: null }));

    try {
      await websocketService.connect(tokenToUse);
      setState(prev => ({ 
        ...prev, 
        isConnected: true, 
        isConnecting: false, 
        error: null 
      }));
    } catch (error) {
      setState(prev => ({ 
        ...prev, 
        isConnected: false, 
        isConnecting: false, 
        error: error instanceof Error ? error.message : 'Connection failed' 
      }));
    }
  }, [token]);

  /**
   * Disconnect from WebSocket
   */
  const disconnect = useCallback(() => {
    websocketService.disconnect();
    setState(prev => ({ 
      ...prev, 
      isConnected: false, 
      isConnecting: false 
    }));
  }, []);

  /**
   * Subscribe to exercise updates
   */
  const subscribeToExercise = useCallback((exerciseId: string) => {
    websocketService.subscribeToExercise(exerciseId);
  }, []);

  /**
   * Unsubscribe from exercise updates
   */
  const unsubscribeFromExercise = useCallback((exerciseId: string) => {
    websocketService.unsubscribeFromExercise(exerciseId);
  }, []);

  /**
   * Add message handler
   */
  const addMessageHandler = useCallback((messageType: string, handler: MessageHandler) => {
    const wrappedHandler: MessageHandler = (message) => {
      setState(prev => ({ ...prev, lastMessage: message }));
      handler(message);
    };

    handlersRef.current.set(`${messageType}_${Math.random()}`, wrappedHandler);
    websocketService.addMessageHandler(messageType, wrappedHandler);

    // Return cleanup function
    return () => {
      websocketService.removeMessageHandler(messageType, wrappedHandler);
    };
  }, []);

  /**
   * Auto-connect on mount if enabled
   */
  useEffect(() => {
    if (autoConnect && token && !state.isConnected && !state.isConnecting) {
      connect();
    }
  }, [autoConnect, token, connect, state.isConnected, state.isConnecting]);

  /**
   * Cleanup on unmount
   */
  useEffect(() => {
    return () => {
      // Clean up all handlers
      handlersRef.current.forEach((handler, key) => {
        const messageType = key.split('_')[0];
        websocketService.removeMessageHandler(messageType, handler);
      });
      handlersRef.current.clear();
    };
  }, []);

  return {
    ...state,
    connect,
    disconnect,
    subscribeToExercise,
    unsubscribeFromExercise,
    addMessageHandler
  };
}

/**
 * Hook for exercise-specific WebSocket functionality
 */
export function useExerciseWebSocket(exerciseId: string, options: UseWebSocketOptions = {}) {
  const webSocket = useWebSocket(options);
  const [exerciseStatus, setExerciseStatus] = useState<string | null>(null);
  const [exerciseProgress, setExerciseProgress] = useState<number>(0);
  const [currentStep, setCurrentStep] = useState<string | null>(null);
  const [findings, setFindings] = useState<any[]>([]);

  // Subscribe to exercise when connected
  useEffect(() => {
    if (webSocket.isConnected && exerciseId) {
      webSocket.subscribeToExercise(exerciseId);
      
      return () => {
        webSocket.unsubscribeFromExercise(exerciseId);
      };
    }
  }, [webSocket.isConnected, exerciseId, webSocket]);

  // Handle exercise status updates
  useEffect(() => {
    const cleanup = webSocket.addMessageHandler('exercise_status', (message) => {
      if (message.exercise_id === exerciseId) {
        setExerciseStatus(message.data.status);
      }
    });

    return cleanup;
  }, [webSocket, exerciseId]);

  // Handle exercise progress updates
  useEffect(() => {
    const cleanup = webSocket.addMessageHandler('exercise_progress', (message) => {
      if (message.exercise_id === exerciseId) {
        setExerciseProgress(message.data.progress || 0);
        setCurrentStep(message.data.current_step || null);
      }
    });

    return cleanup;
  }, [webSocket, exerciseId]);

  // Handle new findings
  useEffect(() => {
    const cleanup = webSocket.addMessageHandler('exercise_finding', (message) => {
      if (message.exercise_id === exerciseId) {
        setFindings(prev => [...prev, message.data.finding]);
      }
    });

    return cleanup;
  }, [webSocket, exerciseId]);

  // Handle exercise completion
  useEffect(() => {
    const cleanup = webSocket.addMessageHandler('exercise_completed', (message) => {
      if (message.exercise_id === exerciseId) {
        setExerciseStatus(message.data.status);
        setExerciseProgress(100);
        setCurrentStep('Completed');
      }
    });

    return cleanup;
  }, [webSocket, exerciseId]);

  return {
    ...webSocket,
    exerciseStatus,
    exerciseProgress,
    currentStep,
    findings
  };
}

/**
 * Hook for system notifications
 */
export function useSystemNotifications(options: UseWebSocketOptions = {}) {
  const webSocket = useWebSocket(options);
  const [notifications, setNotifications] = useState<any[]>([]);

  // Handle system notifications
  useEffect(() => {
    const cleanup = webSocket.addMessageHandler('system_notification', (message) => {
      const notification = {
        id: Date.now(),
        message: message.data.message,
        level: message.data.level || 'info',
        timestamp: message.timestamp,
        ...message.data
      };
      
      setNotifications(prev => [notification, ...prev].slice(0, 50)); // Keep last 50 notifications
    });

    return cleanup;
  }, [webSocket]);

  const clearNotifications = useCallback(() => {
    setNotifications([]);
  }, []);

  const removeNotification = useCallback((id: number) => {
    setNotifications(prev => prev.filter(n => n.id !== id));
  }, []);

  return {
    ...webSocket,
    notifications,
    clearNotifications,
    removeNotification
  };
}