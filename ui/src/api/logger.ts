/**
 * Simple logger utility
 */

// Log levels
const LOG_LEVELS: Record<string, number> = {
  DEBUG: 0,
  INFO: 1,
  WARN: 2,
  ERROR: 3
} as const;

// Current log level (can be changed at runtime)
let currentLogLevel: number = LOG_LEVELS.INFO;

// Enable/disable logging to console
let loggingEnabled: boolean = true;

interface Logger {
  debug: (message: string, data?: any) => void;
  info: (message: string, data?: any) => void;
  warn: (message: string, data?: any) => void;
  error: (message: string, data?: any) => void;
}

/**
 * Create a logger instance with a specific context
 */
export function createLogger(context: string): Logger {
  return {
    debug: (message: string, data?: any) => log(LOG_LEVELS.DEBUG, context, message, data),
    info: (message: string, data?: any) => log(LOG_LEVELS.INFO, context, message, data),
    warn: (message: string, data?: any) => log(LOG_LEVELS.WARN, context, message, data),
    error: (message: string, data?: any) => log(LOG_LEVELS.ERROR, context, message, data)
  };
}

/**
 * Internal log function
 */
function log(level: number, context: string, message: string, data?: any): void {
  if (!loggingEnabled || level < currentLogLevel) {
    return;
  }

  const timestamp = new Date().toISOString();
  const levelName = Object.keys(LOG_LEVELS).find(key => LOG_LEVELS[key] === level);

  // Log data object for potential future use (structured logging)
  // const logData = {
  //   timestamp,
  //   level: levelName,
  //   context,
  //   message,
  //   ...(data ? { data } : {})
  // };

  switch (level) {
    case LOG_LEVELS.DEBUG:
      console.debug(`[${timestamp}] [${levelName}] [${context}] ${message}`, data || '');
      break;
    case LOG_LEVELS.INFO:
      console.info(`[${timestamp}] [${levelName}] [${context}] ${message}`, data || '');
      break;
    case LOG_LEVELS.WARN:
      console.warn(`[${timestamp}] [${levelName}] [${context}] ${message}`, data || '');
      break;
    case LOG_LEVELS.ERROR:
      console.error(`[${timestamp}] [${levelName}] [${context}] ${message}`, data || '');
      break;
    default:
      console.log(`[${timestamp}] [UNKNOWN] [${context}] ${message}`, data || '');
      break;
  }
}

/**
 * Set the current log level
 */
export function setLogLevel(level: number): void {
  if (LOG_LEVELS[level] !== undefined) {
    currentLogLevel = LOG_LEVELS[level];
  }
}

/**
 * Enable or disable logging
 */
export function enableLogging(enabled: boolean): void {
  loggingEnabled = enabled;
}

// Export the logger
const logger = {
  createLogger,
  setLogLevel,
  enableLogging,
  LOG_LEVELS
};

export default logger;
