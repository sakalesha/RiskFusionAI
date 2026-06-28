import { API_URL } from "../config";
type LogLevel = 'INFO' | 'WARN' | 'ERROR' | 'FATAL' | 'INTERACTION';

export class Logger {
  static async sendTelemetry(level: LogLevel, message: string, context?: Record<string, any>, error?: Error) {
    const payload = {
      level,
      message,
      timestamp: new Date().toISOString(),
      context: context || null,
      stack_trace: error?.stack || null
    };

    try {
      await fetch(`${API_URL}/api/telemetry`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
    } catch (e) {
      // Fallback if telemetry server is down, avoid infinite loops
      console.error("Telemetry failure:", e);
    }
  }

  static info(message: string, context?: Record<string, any>) {
    console.info(`[INFO] ${message}`, context || '');
  }

  static warn(message: string, context?: Record<string, any>) {
    console.warn(`[WARN] ${message}`, context || '');
    // Send warnings to telemetry as they might indicate connection issues
    this.sendTelemetry('WARN', message, context);
  }

  static error(message: string, error?: unknown, context?: Record<string, any>) {
    console.error(`[ERROR] ${message}`, error, context || '');
    this.sendTelemetry('ERROR', message, context, error instanceof Error ? error : undefined);
  }

  static fatal(message: string, error?: unknown, context?: Record<string, any>) {
    console.error(`[FATAL] ${message}`, error, context || '');
    this.sendTelemetry('FATAL', message, context, error instanceof Error ? error : undefined);
  }

  static interaction(message: string, context?: Record<string, any>) {
    console.log(`[INTERACTION] ${message}`, context || '');
    this.sendTelemetry('INTERACTION', message, context);
  }
}

export const logger = Logger;
