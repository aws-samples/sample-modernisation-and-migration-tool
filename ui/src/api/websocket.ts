// import { createLogger } from './logger';
// import { CONFIG, getConfig } from '../config';

interface Logger {
  debug: (message: any, ...args: any[]) => void;
  info: (message: any, ...args: any[]) => void;
  warn: (message: any, ...args: any[]) => void;
  error: (message: any, ...args: any[]) => void;
}

const logger: Logger = {
  debug: console.debug,
  info: console.info,
  warn: console.warn,
  error: console.error
};

type MessageHandler = (data: any) => void;

// WebSocket connection state
let wsConnection: WebSocket | null = null;
let sessionId: string | null = null;
let connectionPromise: Promise<WebSocket> | null = null;
let messageHandlers: Map<string, MessageHandler> = new Map();
let keepAliveInterval: NodeJS.Timeout | null = null;
let isManualClose = false;

/**
 * Connect to WebSocket API with authentication
 */
export async function connectWebSocket(newSessionId: string): Promise<WebSocket> {
  // If we already have a connection with this session ID, return it
  if (wsConnection && wsConnection.readyState === WebSocket.OPEN && sessionId === newSessionId) {
    logger.debug('Reusing existing WebSocket connection', { sessionId });
    return wsConnection;
  }

  // If we have a connection promise in progress, wait for it
  if (connectionPromise) {
    return connectionPromise;
  }

  // Create a new connection promise
  connectionPromise = (async (): Promise<WebSocket> => {
    try {
      // Close existing connection if any
      if (wsConnection && wsConnection.readyState !== WebSocket.CLOSED) {
        wsConnection.close();
      }

      // Get WebSocket API endpoint from aws-exports.json
      let wsApiEndpoint: string;
      try {
        const response = await fetch('/aws-exports.json');
        const awsExports = await response.json();
        wsApiEndpoint = awsExports.API?.WebSocket?.endpoint;
      } catch (error) {
        // Fallback to environment variable
        wsApiEndpoint = process.env.REACT_APP_WS_API_URI || '';
      }

      if (!wsApiEndpoint) {
        throw new Error('WebSocket API endpoint not configured');
      }

      // Get JWT token for authentication
      const { fetchAuthSession } = await import('aws-amplify/auth');
      const session = await fetchAuthSession();
      const idToken = session.tokens?.idToken?.toString();

      if (!idToken) {
        throw new Error('No authentication token available');
      }

      // Store the session ID
      sessionId = newSessionId;

      // Create WebSocket connection with both Authorization token and session ID
      const wsUrl = `${wsApiEndpoint}?Authorization=${encodeURIComponent(idToken)}&session_id=${encodeURIComponent(sessionId)}`;
      logger.info('Connecting to WebSocket', { wsUrl: wsUrl.replace(idToken, '[TOKEN]'), sessionId });

      return new Promise((resolve, reject) => {
        const ws = new WebSocket(wsUrl);

        ws.onopen = () => {
          logger.info('WebSocket connection established', { sessionId });
          wsConnection = ws;

          // Start keep-alive ping to prevent connection timeout
          startKeepAlive();

          resolve(ws);
        };

        ws.onclose = (event) => {
          logger.info('WebSocket connection closed', {
            code: event.code,
            reason: event.reason,
            sessionId,
            wasCleanClose: event.wasClean
          });

          // Stop keep-alive
          stopKeepAlive();

          if (wsConnection === ws) {
            wsConnection = null;

            // Only clear sessionId if this was a manual close or page unload
            if (isManualClose || event.code === 1001) {
              sessionId = null;
            }
          }

          // Reset manual close flag
          isManualClose = false;
        };

        ws.onerror = (error) => {
          logger.error('WebSocket connection error', { error, sessionId });
          stopKeepAlive();
          reject(error);
        };

        ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);

            // Handle ping/pong for keep-alive
            if (data.type === 'pong') {
              logger.debug('Received keep-alive pong');
              return;
            }

            logger.debug('WebSocket message received', {
              type: data.type,
              sessionId: data.session_id
            });

            // Route message to appropriate handler
            if (data.type && messageHandlers.has(data.type)) {
              const handler = messageHandlers.get(data.type);
              if (handler) {
                handler(data);
              }
            } else {
              logger.debug('No handler registered for message type', { type: data.type });
            }
          } catch (error) {
            logger.error('Error processing WebSocket message', { error, rawData: event.data });
          }
        };
      });
    } catch (error) {
      logger.error('Failed to connect to WebSocket', { error });
      throw error;
    } finally {
      connectionPromise = null;
    }
  })();

  return connectionPromise;
}

/**
 * Start keep-alive ping to prevent connection timeout
 */
function startKeepAlive(): void {
  // Clear any existing interval
  stopKeepAlive();

  // Send ping every 15 seconds to keep connection alive
  keepAliveInterval = setInterval(() => {
    if (wsConnection && wsConnection.readyState === WebSocket.OPEN) {
      try {
        wsConnection.send(JSON.stringify({ type: 'ping', timestamp: Date.now() }));
        logger.debug('Sent keep-alive ping');
      } catch (error) {
        logger.error('Error sending keep-alive ping', { error });
        stopKeepAlive();
      }
    } else {
      stopKeepAlive();
    }
  }, 15000); // 15 seconds
}

/**
 * Stop keep-alive ping
 */
function stopKeepAlive(): void {
  if (keepAliveInterval) {
    clearInterval(keepAliveInterval);
    keepAliveInterval = null;
  }
}

/**
 * Register a handler for specific message types
 */
export function registerMessageHandler(type: string, handler: MessageHandler): void {
  messageHandlers.set(type, handler);
  logger.debug('Registered WebSocket message handler', { type });
}

/**
 * Send a message through the WebSocket connection
 */
export async function sendWebSocketMessage(message: any): Promise<boolean> {
  // Check if we have a valid connection
  if (!wsConnection || wsConnection.readyState !== WebSocket.OPEN) {
    logger.warn('Cannot send message - WebSocket not connected', {
      connectionState: wsConnection ? wsConnection.readyState : 'null',
      sessionId
    });

    // If we have a session ID, try to reconnect
    if (sessionId && !connectionPromise) {
      logger.info('Attempting to reconnect WebSocket before sending message');
      try {
        await connectWebSocket(sessionId);
      } catch (error) {
        logger.error('Failed to reconnect WebSocket', { error });
        return false;
      }
    } else {
      return false;
    }
  }

  try {
    const messageStr = JSON.stringify(message);
    wsConnection!.send(messageStr);
    logger.debug('WebSocket message sent', { type: message.type, sessionId: message.session_id });
    return true;
  } catch (error) {
    logger.error('Error sending WebSocket message', { error, message });
    return false;
  }
}

/**
 * Close the WebSocket connection
 */
export function closeWebSocket(): void {
  if (wsConnection) {
    logger.info('Manually closing WebSocket connection');
    isManualClose = true;
    stopKeepAlive();
    wsConnection.close(1000, 'Manual close'); // Use normal closure code
    wsConnection = null;
    sessionId = null;
  }
}

/**
 * Get the current WebSocket connection state
 */
export function getWebSocketState(): number {
  return wsConnection ? wsConnection.readyState : WebSocket.CLOSED;
}

/**
 * Check if WebSocket is connected
 */
export function isWebSocketConnected(): boolean {
  return wsConnection !== null && wsConnection.readyState === WebSocket.OPEN;
}

// Handle page unload to properly close WebSocket connection
if (typeof window !== 'undefined') {
  window.addEventListener('beforeunload', () => {
    if (wsConnection && wsConnection.readyState === WebSocket.OPEN) {
      logger.info('Page unloading - closing WebSocket connection');
      isManualClose = true;
      stopKeepAlive();
      wsConnection.close(1001, 'Page unload'); // Use "going away" code
    }
  });

  // Handle visibility change to maintain connection when tab becomes hidden/visible
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible' && wsConnection && wsConnection.readyState === WebSocket.CLOSED && sessionId) {
      logger.info('Tab became visible - attempting to reconnect WebSocket');
      // Attempt to reconnect with the same session ID
      connectWebSocket(sessionId).catch(error => {
        logger.error('Failed to reconnect WebSocket on visibility change', { error });
      });
    }
  });
}

// Handle page unload to properly close WebSocket connection
if (typeof window !== 'undefined') {
  window.addEventListener('beforeunload', () => {
    if (wsConnection && wsConnection.readyState === WebSocket.OPEN) {
      logger.info('Page unloading - closing WebSocket connection');
      isManualClose = true;
      stopKeepAlive();
      wsConnection.close(1001, 'Page unload'); // Use "going away" code
    }
  });

  // Handle visibility change to maintain connection when tab becomes hidden/visible
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible' && wsConnection && wsConnection.readyState === WebSocket.CLOSED && sessionId) {
      logger.info('Tab became visible - attempting to reconnect WebSocket');
      // Attempt to reconnect with the same session ID
      connectWebSocket(sessionId).catch(error => {
        logger.error('Failed to reconnect WebSocket on visibility change', { error });
      });
    }
  });
}
