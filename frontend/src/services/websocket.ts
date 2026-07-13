/**
 * WebSocket client service for real-time communication.
 * Handles connection, authentication, and message handling.
 */

export interface WebSocketMessage {
  type: string;
  timestamp: string;
  data: Record<string, any>;
  exercise_id?: string;
  user_id?: string;
}

export interface ExerciseStatusUpdate {
  status: string;
  message: string;
  target_domain?: string;
  started_at?: string;
}

export interface ExerciseProgressUpdate {
  current_step: string;
  progress: number;
  step_details?: Record<string, any>;
  updated_at: string;
}

export interface SecurityFinding {
  id: string;
  title: string;
  description: string;
  severity: string;
  cvss_score: number;
  affected_assets: string[];
  discovered_at: string;
}

export type MessageHandler = (message: WebSocketMessage) => void;

export class WebSocketService {
  private ws: WebSocket | null = null;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectDelay = 1000;
  private messageHandlers: Map<string, MessageHandler[]> = new Map();
  private isAuthenticated = false;
  private authToken: string | null = null;
  private subscribedExercises: Set<string> = new Set();

  constructor(private baseUrl: string) {}

  /**
   * Connect to WebSocket server
   */
  connect(token: string): Promise<void> {
    return new Promise((resolve, reject) => {
      try {
        const wsUrl = this.baseUrl.replace('http', 'ws') + '/api/v1/ws/connect';
        this.ws = new WebSocket(wsUrl);
        this.authToken = token;

        this.ws.onopen = () => {
          console.log('WebSocket connected');
          this.reconnectAttempts = 0;
          this.setupHeartbeat();
        };

        this.ws.onmessage = (event) => {
          try {
            const message: WebSocketMessage = JSON.parse(event.data);
            this.handleMessage(message);
            
            // Resolve on successful authentication
            if (message.type === 'auth_success') {
              this.isAuthenticated = true;
              resolve();
            } else if (message.type === 'auth_failed') {
              reject(new Error('Authentication failed'));
            }
          } catch (error) {
            console.error('Error parsing WebSocket message:', error);
          }
        };

        this.ws.onclose = (event) => {
          console.log('WebSocket disconnected:', event.code, event.reason);
          this.isAuthenticated = false;
          this.handleReconnect();
        };

        this.ws.onerror = (error) => {
          console.error('WebSocket error:', error);
          reject(error);
        };

        // Send authentication after connection opens
        this.ws.onopen = () => {
          console.log('WebSocket connected, authenticating...');
          this.authenticate(token);
        };

      } catch (error) {
        reject(error);
      }
    });
  }

  /**
   * Disconnect from WebSocket server
   */
  disconnect(): void {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    this.isAuthenticated = false;
    this.subscribedExercises.clear();
  }

  /**
   * Authenticate the WebSocket connection
   */
  private authenticate(token: string): void {
    this.sendMessage({
      type: 'authenticate',
      token: token
    });
  }

  /**
   * Subscribe to exercise updates
   */
  subscribeToExercise(exerciseId: string): void {
    if (!this.isAuthenticated) {
      console.warn('Cannot subscribe: not authenticated');
      return;
    }

    this.sendMessage({
      type: 'subscribe_exercise',
      exercise_id: exerciseId
    });

    this.subscribedExercises.add(exerciseId);
  }

  /**
   * Unsubscribe from exercise updates
   */
  unsubscribeFromExercise(exerciseId: string): void {
    if (!this.isAuthenticated) {
      return;
    }

    this.sendMessage({
      type: 'unsubscribe_exercise',
      exercise_id: exerciseId
    });

    this.subscribedExercises.delete(exerciseId);
  }

  /**
   * Add message handler for specific message type
   */
  addMessageHandler(messageType: string, handler: MessageHandler): void {
    if (!this.messageHandlers.has(messageType)) {
      this.messageHandlers.set(messageType, []);
    }
    this.messageHandlers.get(messageType)!.push(handler);
  }

  /**
   * Remove message handler
   */
  removeMessageHandler(messageType: string, handler: MessageHandler): void {
    const handlers = this.messageHandlers.get(messageType);
    if (handlers) {
      const index = handlers.indexOf(handler);
      if (index > -1) {
        handlers.splice(index, 1);
      }
    }
  }

  /**
   * Send message to server
   */
  private sendMessage(message: Record<string, any>): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message));
    } else {
      console.warn('WebSocket not connected, cannot send message');
    }
  }

  /**
   * Handle incoming message
   */
  private handleMessage(message: WebSocketMessage): void {
    console.log('Received WebSocket message:', message);

    // Call handlers for this message type
    const handlers = this.messageHandlers.get(message.type);
    if (handlers) {
      handlers.forEach(handler => {
        try {
          handler(message);
        } catch (error) {
          console.error('Error in message handler:', error);
        }
      });
    }

    // Call handlers for all messages
    const allHandlers = this.messageHandlers.get('*');
    if (allHandlers) {
      allHandlers.forEach(handler => {
        try {
          handler(message);
        } catch (error) {
          console.error('Error in global message handler:', error);
        }
      });
    }
  }

  /**
   * Setup heartbeat to keep connection alive
   */
  private setupHeartbeat(): void {
    setInterval(() => {
      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        this.sendMessage({ type: 'heartbeat' });
      }
    }, 30000); // Send heartbeat every 30 seconds
  }

  /**
   * Handle reconnection logic
   */
  private handleReconnect(): void {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++;
      const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1);
      
      console.log(`Attempting to reconnect in ${delay}ms (attempt ${this.reconnectAttempts})`);
      
      setTimeout(() => {
        if (this.authToken) {
          this.connect(this.authToken).catch(error => {
            console.error('Reconnection failed:', error);
          });
        }
      }, delay);
    } else {
      console.error('Max reconnection attempts reached');
    }
  }

  /**
   * Get connection status
   */
  get isConnected(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN && this.isAuthenticated;
  }

  /**
   * Get subscribed exercises
   */
  get getSubscribedExercises(): string[] {
    return Array.from(this.subscribedExercises);
  }
}

// Create singleton instance
export const websocketService = new WebSocketService(
  process.env.REACT_APP_API_URL || 'http://localhost:8000'
);