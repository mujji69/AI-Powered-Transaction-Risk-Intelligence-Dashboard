import { useEffect, useState } from 'react';
import { Shield, Upload, FileJson, Loader2, RefreshCcw, ArrowLeft } from 'lucide-react';
import { toast } from 'sonner';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
const ADMIN_ACCESS_CODE = import.meta.env.VITE_ADMIN_ACCESS_CODE || 'admin123';

interface ModelStatus {
  ready?: boolean;
  mode?: string;
  version?: string;
  trained_rows?: number;
  metrics?: Record<string, unknown>;
}

export function AdminModelConsole() {
  const [accessCode, setAccessCode] = useState('');
  const [isAuthorized, setIsAuthorized] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [status, setStatus] = useState<ModelStatus | null>(null);
  const [jsonText, setJsonText] = useState('');

  const fetchStatus = async () => {
    setIsLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/model/status`);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const payload = await response.json();
      setStatus(payload);
    } catch {
      toast.error('Failed to fetch model status');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (isAuthorized) {
      fetchStatus();
    }
  }, [isAuthorized]);

  const trainCsv = async (file: File) => {
    setIsLoading(true);
    const formData = new FormData();
    formData.append('file', file);
    try {
      const response = await fetch(`${API_BASE_URL}/api/model/train/csv`, {
        method: 'POST',
        headers: {
          'x-admin-key': accessCode,
        },
        body: formData,
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload?.detail || 'CSV model training failed');
      toast.success(`Model trained: ${payload.modelMode || 'unknown'} / ${payload.modelVersion || 'n/a'}`);
      await fetchStatus();
    } catch (error: any) {
      toast.error(error?.message || 'CSV model training failed');
    } finally {
      setIsLoading(false);
    }
  };

  const trainJson = async () => {
    if (!jsonText.trim()) return;
    setIsLoading(true);
    try {
      const parsed = JSON.parse(jsonText);
      const payload = Array.isArray(parsed) ? parsed : [parsed];
      const response = await fetch(`${API_BASE_URL}/api/model/train/json`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'x-admin-key': accessCode,
        },
        body: JSON.stringify(payload),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result?.detail || 'JSON model training failed');
      toast.success(`Model trained: ${result.modelMode || 'unknown'} / ${result.modelVersion || 'n/a'}`);
      await fetchStatus();
    } catch (error: any) {
      toast.error(error?.message || 'JSON model training failed');
    } finally {
      setIsLoading(false);
    }
  };

  if (!isAuthorized) {
    return (
      <div className="size-full bg-gradient-to-br from-zinc-950 via-zinc-900 to-zinc-950 flex items-center justify-center p-6">
        <div className="w-full max-w-md bg-gradient-to-br from-zinc-900 to-zinc-950 rounded-3xl p-8 border border-zinc-800/50 shadow-2xl">
          <div className="flex items-center gap-3 mb-6">
            <div className="bg-indigo-600 p-3 rounded-2xl">
              <Shield className="w-7 h-7 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-semibold text-white">Admin Model Console</h1>
              <p className="text-zinc-400 text-sm">Restricted endpoint: /admin</p>
            </div>
          </div>
          <div className="space-y-4">
            <input
              type="password"
              value={accessCode}
              onChange={(e) => setAccessCode(e.target.value)}
              placeholder="Enter admin access code"
              className="w-full bg-zinc-800/50 border border-zinc-700/50 rounded-xl px-4 py-3 text-white placeholder-zinc-500 focus:outline-none focus:border-indigo-500/60"
            />
            <button
              onClick={() => {
                if (accessCode === ADMIN_ACCESS_CODE) {
                  setIsAuthorized(true);
                  toast.success('Admin access granted');
                } else {
                  toast.error('Invalid access code');
                }
              }}
              className="w-full bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl py-3 font-medium transition-all"
            >
              Access Admin Console
            </button>
            <button
              onClick={() => (window.location.pathname = '/')}
              className="w-full bg-zinc-800 hover:bg-zinc-700 text-zinc-200 rounded-xl py-2.5 text-sm transition-all inline-flex items-center justify-center gap-2"
            >
              <ArrowLeft className="w-4 h-4" />
              Back to Customer Dashboard
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="size-full bg-gradient-to-br from-zinc-950 via-zinc-900 to-zinc-950 overflow-auto p-6">
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="bg-gradient-to-br from-zinc-900 to-zinc-950 rounded-2xl p-6 border border-zinc-800/50">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold text-white">Model Operations</h2>
            <button
              onClick={fetchStatus}
              disabled={isLoading}
              className="bg-zinc-800 hover:bg-zinc-700 text-zinc-200 rounded-lg px-3 py-2 text-sm inline-flex items-center gap-2 disabled:opacity-50"
            >
              <RefreshCcw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
              Refresh Status
            </button>
          </div>
          <div className="text-sm text-zinc-300 grid grid-cols-1 md:grid-cols-4 gap-3">
            <div className="bg-zinc-800/50 rounded-lg p-3 border border-zinc-700/60">Ready: {String(status?.ready ?? false)}</div>
            <div className="bg-zinc-800/50 rounded-lg p-3 border border-zinc-700/60">Mode: {status?.mode || 'n/a'}</div>
            <div className="bg-zinc-800/50 rounded-lg p-3 border border-zinc-700/60">Version: {status?.version || 'n/a'}</div>
            <div className="bg-zinc-800/50 rounded-lg p-3 border border-zinc-700/60">Rows: {status?.trained_rows ?? 0}</div>
          </div>
          <div className="mt-4 bg-zinc-900/60 rounded-xl p-4 border border-zinc-800/70">
            <p className="text-zinc-400 text-xs mb-2">Metrics (JSON)</p>
            <pre className="text-xs text-zinc-300 whitespace-pre-wrap">
              {JSON.stringify(status?.metrics || {}, null, 2)}
            </pre>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-gradient-to-br from-zinc-900 to-zinc-950 rounded-2xl p-6 border border-zinc-800/50">
            <label className="text-zinc-300 text-sm mb-3 block flex items-center gap-2">
              <Upload className="w-4 h-4" />
              Train Model with Labeled CSV
            </label>
            <label className="block bg-zinc-800/50 hover:bg-zinc-800 border-2 border-dashed border-zinc-700/50 rounded-xl px-4 py-10 cursor-pointer transition-all text-center">
              <span className="text-zinc-300 text-sm">Upload labeled CSV file</span>
              <input
                type="file"
                accept=".csv"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) {
                    void trainCsv(file);
                  }
                  e.target.value = '';
                }}
                disabled={isLoading}
              />
            </label>
          </div>

          <div className="bg-gradient-to-br from-zinc-900 to-zinc-950 rounded-2xl p-6 border border-zinc-800/50">
            <label className="text-zinc-300 text-sm mb-3 block flex items-center gap-2">
              <FileJson className="w-4 h-4" />
              Train Model with Labeled JSON
            </label>
            <textarea
              value={jsonText}
              onChange={(e) => setJsonText(e.target.value)}
              placeholder='[{"account_id":"ACC1","timestamp":"2026-04-24 09:00","amount":10000,"channel":"IBFT","device_id":"DEV1","location":"Karachi","label":"flagged"}]'
              className="w-full h-36 bg-zinc-800/50 border border-zinc-700/50 rounded-xl px-4 py-3 text-white placeholder-zinc-500 focus:outline-none focus:border-indigo-500/50 font-mono text-xs resize-none"
            />
            <button
              onClick={trainJson}
              disabled={isLoading || !jsonText.trim()}
              className="w-full mt-3 bg-indigo-600 hover:bg-indigo-700 disabled:bg-zinc-800 disabled:text-zinc-600 text-white rounded-xl py-2.5 text-sm font-medium transition-all inline-flex items-center justify-center gap-2"
            >
              {isLoading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Training...
                </>
              ) : (
                'Train with JSON'
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
