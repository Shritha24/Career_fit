import React, { Component, ErrorInfo, ReactNode } from 'react';
import { AlertTriangle, RefreshCw, ArrowLeft, Home } from 'lucide-react';

interface Props {
  children: ReactNode;
  fallbackTitle?: string;
  fallbackMessage?: string;
  onReset?: () => void;
}

interface State {
  hasError: boolean;
  error: Error | null;
  errorInfo: ErrorInfo | null;
  errorId: string;
}

export class ErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
    error: null,
    errorInfo: null,
    errorId: ''
  };

  public static getDerivedStateFromError(error: Error): State {
    const randomId = Math.random().toString(36).substring(2, 9).toUpperCase();
    return {
      hasError: true,
      error,
      errorInfo: null,
      errorId: `ERR-${Date.now().toString(36).toUpperCase()}-${randomId}`
    };
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('ErrorBoundary caught an unhandled React runtime error:', error, errorInfo);
    this.setState({ errorInfo });
  }

  private handleReset = () => {
    if (this.props.onReset) {
      this.props.onReset();
    }
    this.setState({ hasError: false, error: null, errorInfo: null });
  };

  private handleGoBack = () => {
    window.history.back();
  };

  private handleGoHome = () => {
    window.location.href = '/admin/dashboard';
  };

  public render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-[70vh] flex items-center justify-center p-6 bg-slate-50">
          <div className="max-w-xl w-full bg-white rounded-2xl shadow-xl border border-slate-200 p-8 text-center space-y-6 animate-in fade-in zoom-in duration-200">
            <div className="w-16 h-16 bg-amber-100 text-amber-600 rounded-2xl flex items-center justify-center mx-auto shadow-inner">
              <AlertTriangle className="w-9 h-9 stroke-[2.2]" />
            </div>

            <div className="space-y-2">
              <h2 className="text-2xl font-bold text-navy-950">
                {this.props.fallbackTitle || 'Something went wrong'}
              </h2>
              <p className="text-sm text-slate-600 max-w-md mx-auto">
                {this.props.fallbackMessage ||
                  'The application encountered an unexpected runtime error while rendering this view. Your session and data remain safe.'}
              </p>
              <div className="inline-block px-3 py-1 bg-slate-100 text-slate-700 font-mono text-xs rounded-full border border-slate-200">
                Error ID: <span className="font-bold">{this.state.errorId}</span>
              </div>
            </div>

            {/* Error Details (Collapsible) */}
            {this.state.error && (
              <details className="text-left bg-slate-50 border border-slate-200 rounded-xl p-3 text-xs text-slate-700 font-mono overflow-hidden">
                <summary className="font-bold text-slate-800 cursor-pointer select-none">
                  Technical Details ({this.state.error.name})
                </summary>
                <div className="mt-2 text-[11px] text-red-600 whitespace-pre-wrap max-h-36 overflow-y-auto bg-white p-2.5 rounded-lg border border-slate-200">
                  {this.state.error.message}
                  {this.state.error.stack && (
                    <div className="text-slate-500 mt-2 text-[10px] whitespace-pre-wrap">
                      {this.state.error.stack}
                    </div>
                  )}
                </div>
              </details>
            )}

            {/* Action Buttons */}
            <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
              <button
                onClick={this.handleReset}
                className="px-5 py-2.5 bg-amber-400 hover:bg-amber-500 text-navy-950 font-bold text-sm rounded-xl shadow-sm transition-colors inline-flex items-center gap-2"
              >
                <RefreshCw className="w-4 h-4" />
                Retry View
              </button>
              <button
                onClick={this.handleGoBack}
                className="px-4 py-2.5 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold text-sm rounded-xl transition-colors inline-flex items-center gap-2"
              >
                <ArrowLeft className="w-4 h-4" />
                Go Back
              </button>
              <button
                onClick={this.handleGoHome}
                className="px-4 py-2.5 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold text-sm rounded-xl transition-colors inline-flex items-center gap-2"
              >
                <Home className="w-4 h-4" />
                Dashboard
              </button>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
export default ErrorBoundary;
