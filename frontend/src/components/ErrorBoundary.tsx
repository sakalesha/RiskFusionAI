import { Component } from "react";
import type { ErrorInfo, ReactNode } from "react";
import { logger } from "../utils/logger";
import { ServerCrash } from "lucide-react";

interface Props {
  children?: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
    error: null
  };

  public static getDerivedStateFromError(error: Error): State {
    // Update state so the next render will show the fallback UI.
    return { hasError: true, error };
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    logger.fatal("UI Crash detected by ErrorBoundary", error, {
      stack: errorInfo.componentStack
    });
  }

  public render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center text-slate-100 p-6 font-sans">
          <div className="bg-rose-950/40 border border-rose-800/50 p-8 rounded-2xl max-w-lg w-full text-center shadow-[0_0_30px_rgba(225,29,72,0.15)]">
            <ServerCrash className="w-16 h-16 text-rose-500 mx-auto mb-6" />
            <h1 className="text-2xl font-bold text-white mb-2">SYSTEM UI FAILURE</h1>
            <p className="text-slate-300 mb-6">
              A critical rendering error occurred in the dashboard interface. This failure has been logged to telemetry.
            </p>
            <div className="bg-slate-900/80 p-4 rounded text-left overflow-auto text-xs font-mono text-rose-300 mb-6 border border-rose-900/50">
              {this.state.error?.message}
            </div>
            <button
              onClick={() => window.location.reload()}
              className="bg-rose-600 hover:bg-rose-500 text-white px-6 py-2 rounded-lg font-semibold transition-colors"
            >
              Refresh Dashboard
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
