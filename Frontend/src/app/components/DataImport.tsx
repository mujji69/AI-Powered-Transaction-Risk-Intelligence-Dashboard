import { useState } from 'react';
import { Upload, FileJson, Loader2 } from 'lucide-react';
import { Transaction } from '../utils/mockData';
import { toast } from 'sonner';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

interface DataImportProps {
  onImport: (transactions: Transaction[]) => void;
  onLoadingChange?: (loading: boolean) => void;
}

export function DataImport({ onImport, onLoadingChange }: DataImportProps) {
  const [jsonText, setJsonText] = useState('');
  const [fileName, setFileName] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);

  const normalizeTransaction = (raw: any): Transaction => ({
    id: raw.id,
    accountId: raw.accountId,
    timestamp: new Date(raw.timestamp),
    channel: raw.channel,
    amount: Number(raw.amount),
    status: raw.status,
    confidence: Number(raw.confidence ?? 95),
    deviceId: raw.deviceId,
    geoTag: raw.geoTag,
    flagReason: raw.flagReason,
    flagIcon: raw.flagIcon,
  });

  const runCsvAction = async (file: File) => {
    const endpoint = '/api/import/csv';
    const actionLabel = 'import CSV';
    const formData = new FormData();
    formData.append('file', file);
    const response = await fetch(`${API_BASE_URL}${endpoint}`, { method: 'POST', body: formData });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload?.detail || `Failed to ${actionLabel}`);
    return payload;
  };

  const runJsonAction = async (payload: unknown) => {
    const endpoint = '/api/import/json';
    const actionLabel = 'import JSON';
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result?.detail || `Failed to ${actionLabel}`);
    return result;
  };

  const handleFileUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setFileName(file.name);
    setIsProcessing(true);
    onLoadingChange?.(true);
    runCsvAction(file)
      .then((payload) => {
        const imported = (payload.transactions || []).map(normalizeTransaction);
        onImport(imported);
        toast.success(`Imported ${payload.count ?? imported.length} transactions from CSV`);
        setFileName('');
        event.target.value = '';
      })
      .catch((error) => {
        toast.error(error?.message || 'Failed to process CSV file');
      })
      .finally(() => {
        setIsProcessing(false);
        onLoadingChange?.(false);
      });
  };

  const handleJsonImport = () => {
    if (!jsonText.trim()) return;

    try {
      const data = JSON.parse(jsonText);
      const payload = Array.isArray(data) ? data : [data];
      setIsProcessing(true);
      onLoadingChange?.(true);

      runJsonAction(payload)
        .then((responsePayload) => {
          const imported = (responsePayload.transactions || []).map(normalizeTransaction);
          onImport(imported);
          toast.success(`Imported ${responsePayload.count ?? imported.length} transactions from JSON`);
          setJsonText('');
        })
        .catch((error) => {
          toast.error(error?.message || 'Failed to process JSON');
        })
        .finally(() => {
          setIsProcessing(false);
          onLoadingChange?.(false);
        });
    } catch (error) {
      toast.error('Invalid JSON format');
      console.error(error);
      setIsProcessing(false);
      onLoadingChange?.(false);
    }
  };

  return (
    <div className="bg-gradient-to-br from-zinc-900 to-zinc-950 rounded-2xl p-6 border border-zinc-800/50 mb-6">
      <h3 className="text-white font-semibold mb-4">Import Data</h3>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="text-zinc-400 text-sm mb-2 block flex items-center gap-2">
            <Upload className="w-4 h-4" />
            Upload CSV File
          </label>
          <label className="block bg-zinc-800/50 hover:bg-zinc-800 border-2 border-dashed border-zinc-700/50 hover:border-emerald-500/50 rounded-xl px-4 py-8 cursor-pointer transition-all group text-center">
            <div className="flex flex-col items-center gap-2">
              <Upload className="w-8 h-8 text-zinc-400 group-hover:text-emerald-400 transition-colors" />
              <span className="text-zinc-300 group-hover:text-white transition-colors text-sm">
                {fileName || 'Click to upload or drag CSV file'}
              </span>
              <span className="text-zinc-500 text-xs">Supports .csv format</span>
            </div>
            <input
              type="file"
              accept=".csv"
              onChange={handleFileUpload}
              disabled={isProcessing}
              className="hidden"
            />
          </label>
        </div>

        <div>
          <label className="text-zinc-400 text-sm mb-2 block flex items-center gap-2">
            <FileJson className="w-4 h-4" />
            Add JSON Data
          </label>
          <div className="space-y-2">
            <textarea
              value={jsonText}
              onChange={(e) => setJsonText(e.target.value)}
              placeholder='{"accountId":"PKR123456","amount":10000,"status":"flagged"}'
              className="w-full h-24 bg-zinc-800/50 border border-zinc-700/50 rounded-xl px-4 py-3 text-white placeholder-zinc-500 focus:outline-none focus:border-blue-500/50 focus:ring-2 focus:ring-blue-500/20 transition-all font-mono text-sm resize-none"
            />
            <button
              onClick={handleJsonImport}
              disabled={!jsonText.trim() || isProcessing}
              className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-zinc-800 disabled:text-zinc-600 disabled:cursor-not-allowed text-white rounded-xl py-2.5 font-medium transition-all"
            >
              {isProcessing ? (
                <span className="inline-flex items-center gap-2">
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Importing...
                </span>
              ) : (
                'Import JSON'
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
