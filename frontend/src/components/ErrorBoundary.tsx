import React from 'react';
import { AlertTriangle, RefreshCw } from 'lucide-react';

interface State {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends React.Component<{ children: React.ReactNode }, State> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false, message: '' };
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error?.message || 'Unexpected UI error' };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-[#070B18] text-slate-100 flex items-center justify-center p-6">
          <div className="glass-card max-w-md w-full rounded-2xl p-6 space-y-4 border border-rose-500/40">
            <div className="flex items-center gap-2 text-rose-300 font-bold text-lg">
              <AlertTriangle className="w-6 h-6" />
              <span>PIKACHU AI — UI Recovery</span>
            </div>
            <p className="text-xs text-slate-300">{this.state.message}</p>
            <button
              onClick={() => window.location.reload()}
              className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-yellow-400 text-slate-950 font-bold text-xs cursor-pointer"
            >
              <RefreshCw className="w-4 h-4" /> Reload Application
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
