import { useState, useMemo, useEffect } from 'react';
import { motion } from 'motion/react';
import { Activity, AlertTriangle, TrendingUp, DollarSign, Shield, LogOut, RefreshCw, Trash2, Loader2, Inbox } from 'lucide-react';
import { KPICard } from './components/KPICard';
import { TransactionRow } from './components/TransactionRow';
import { AlertCard } from './components/AlertCard';
import { TransactionModal } from './components/TransactionModal';
import { FilterSidebar } from './components/FilterSidebar';
import { DataImport } from './components/DataImport';
import { AdminModelConsole } from './components/AdminModelConsole';
import { Transaction, Channel } from './utils/mockData';
import { toast } from 'sonner';
import { Toaster } from 'sonner';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
const MAX_TRANSACTIONS = 5000;
const PAGE_SIZE = 50;

function normalizeChannel(value: string): Channel {
  const key = (value || '').toUpperCase();
  if (key === 'ATM') return 'ATM';
  if (key === 'MOBILE') return 'Mobile';
  if (key === 'POS') return 'POS';
  if (key === 'BRANCH') return 'Branch';
  return 'Online';
}

function normalizeStatus(value: string): 'normal' | 'suspicious' | 'flagged' {
  const key = (value || '').toLowerCase();
  if (key === 'flagged') return 'flagged';
  if (key === 'suspicious') return 'suspicious';
  return 'normal';
}

function normalizeTransaction(raw: any): Transaction {
  return {
    id: raw.id,
    accountId: raw.accountId,
    timestamp: new Date(raw.timestamp),
    channel: normalizeChannel(raw.channel),
    amount: Number(raw.amount),
    status: normalizeStatus(raw.status),
    confidence: Number(raw.confidence ?? 95),
    deviceId: raw.deviceId,
    geoTag: raw.geoTag,
    flagReason: raw.flagReason,
    flagIcon: raw.flagIcon,
  };
}

function mergeTransactions(existing: Transaction[], incoming: Transaction[]): Transaction[] {
  const byId = new Map<string, Transaction>();
  // Keep newest API/import copy when the same transaction id exists.
  [...existing, ...incoming].forEach((tx) => byId.set(tx.id, tx));
  return Array.from(byId.values())
    .sort((a, b) => b.timestamp.getTime() - a.timestamp.getTime())
    .slice(0, MAX_TRANSACTIONS);
}

export default function App() {
  const isAdminEndpoint = typeof window !== 'undefined' && window.location.pathname.startsWith('/admin');
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [selectedTransaction, setSelectedTransaction] = useState<Transaction | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedChannel, setSelectedChannel] = useState<Channel | 'all'>('all');
  const [selectedStatus, setSelectedStatus] = useState<'all' | 'normal' | 'suspicious' | 'flagged'>('all');
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [isApiLoading, setIsApiLoading] = useState(false);
  const [isImportLoading, setIsImportLoading] = useState(false);
  const [hasLoadedData, setHasLoadedData] = useState(false);
  const [page, setPage] = useState(1);

  const fetchTransactions = async (manual = false) => {
    setIsApiLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/transactions?limit=${MAX_TRANSACTIONS}`);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      const normalized = (data as any[]).map(normalizeTransaction);

      setTransactions((prev) => {
        const merged = mergeTransactions(prev, normalized);
        const prevIds = new Set(prev.map((t) => t.id));
        const newFlagged = normalized.find((tx) => tx.status === 'flagged' && !prevIds.has(tx.id));
        if (newFlagged) {
          toast.error(`🚨 High-risk transaction detected: ${newFlagged.flagReason || 'Check transaction details'}`, {
            duration: 5000,
          });
        }
        return merged;
      });
      setHasLoadedData(true);
      if (manual) {
        toast.success('Transaction feed refreshed');
      }
    } catch {
      setHasLoadedData(true);
      if (manual) {
        toast.error('Unable to refresh live feed right now');
      } else {
        toast.warning('Backend unavailable. Import CSV/JSON to populate data.');
      }
    } finally {
      setIsApiLoading(false);
    }
  };

  const filteredTransactions = useMemo(() => {
    return transactions.filter((txn) => {
      const matchesSearch =
        txn.accountId.toLowerCase().includes(searchTerm.toLowerCase()) ||
        txn.deviceId.toLowerCase().includes(searchTerm.toLowerCase());
      const matchesChannel =
        selectedChannel === 'all' ||
        txn.channel.toLowerCase() === selectedChannel.toLowerCase();
      const matchesStatus =
        selectedStatus === 'all' ||
        txn.status.toLowerCase() === selectedStatus.toLowerCase();
      return matchesSearch && matchesChannel && matchesStatus;
    });
  }, [transactions, searchTerm, selectedChannel, selectedStatus]);

  useEffect(() => {
    setPage(1);
  }, [searchTerm, selectedChannel, selectedStatus, transactions.length]);

  const totalPages = Math.max(1, Math.ceil(filteredTransactions.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const pageStartIndex = (safePage - 1) * PAGE_SIZE;
  const pageEndIndex = pageStartIndex + PAGE_SIZE;
  const paginatedTransactions = filteredTransactions.slice(pageStartIndex, pageEndIndex);

  const stats = useMemo(() => {
    const total = transactions.length;
    const flagged = transactions.filter((t) => t.status === 'flagged').length;
    const suspicious = transactions.filter((t) => t.status === 'suspicious').length;
    const totalRisk = transactions
      .filter((t) => t.status === 'flagged')
      .reduce((sum, t) => sum + t.amount, 0);

    return { total, flagged, suspicious, totalRisk };
  }, [transactions]);

  const topAlerts = useMemo(() => {
    const alertMap = new Map<string, { count: number; status: 'flagged' | 'suspicious'; icon: string }>();

    transactions.forEach((txn) => {
      if (txn.flagReason && txn.flagIcon) {
        const existing = alertMap.get(txn.flagReason);
        if (existing) {
          existing.count++;
        } else {
          alertMap.set(txn.flagReason, {
            count: 1,
            status: txn.status as 'flagged' | 'suspicious',
            icon: txn.flagIcon,
          });
        }
      }
    });

    return Array.from(alertMap.entries())
      .map(([reason, data]) => ({ reason, ...data }))
      .sort((a, b) => b.count - a.count)
      .slice(0, 6);
  }, [transactions]);

  const handleReview = () => {
    toast.success('Transaction marked as reviewed');
    setSelectedTransaction(null);
  };

  const handleEscalate = () => {
    toast.error('Transaction escalated to Case Management');
    setSelectedTransaction(null);
  };

  const handleLogin = (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoggedIn(true);
    toast.success('Welcome to FraudLens AI');
  };

  const handleSignOut = () => {
    setIsLoggedIn(false);
    toast.success('Signed out successfully');
  };

  const handleImport = (importedTransactions: Transaction[]) => {
    setTransactions((prev) => mergeTransactions(prev, importedTransactions));
    setHasLoadedData(true);
  };

  const handleClearData = () => {
    setTransactions([]);
    setSelectedTransaction(null);
    toast.success('Dashboard data cleared');
  };

  if (isAdminEndpoint) {
    return (
      <>
        <Toaster position="top-right" theme="dark" />
        <AdminModelConsole />
      </>
    );
  }

  if (!isLoggedIn) {
    return (
      <div className="size-full bg-gradient-to-br from-zinc-950 via-zinc-900 to-zinc-950 flex items-center justify-center p-6">
        <Toaster position="top-right" theme="dark" />
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="w-full max-w-md"
        >
          <div className="bg-gradient-to-br from-zinc-900 to-zinc-950 rounded-3xl p-8 border border-zinc-800/50 shadow-2xl">
            <div className="flex items-center gap-3 mb-8">
              <div className="bg-gradient-to-br from-emerald-500 to-emerald-600 p-3 rounded-2xl">
                <Shield className="w-8 h-8 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-semibold text-white">FraudLens AI</h1>
                <p className="text-zinc-400 text-sm">Secure Transaction Monitoring</p>
              </div>
            </div>

            <p className="text-zinc-300 mb-8 text-center">Stay ahead of fraud with real-time AI detection</p>

            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="text-zinc-400 text-sm mb-2 block">Username</label>
                <input
                  type="text"
                  placeholder="Enter username"
                  className="w-full bg-zinc-800/50 border border-zinc-700/50 rounded-xl px-4 py-3 text-white placeholder-zinc-500 focus:outline-none focus:border-emerald-500/50 focus:ring-2 focus:ring-emerald-500/20 transition-all"
                />
              </div>
              <div>
                <label className="text-zinc-400 text-sm mb-2 block">Password</label>
                <input
                  type="password"
                  placeholder="Enter password"
                  className="w-full bg-zinc-800/50 border border-zinc-700/50 rounded-xl px-4 py-3 text-white placeholder-zinc-500 focus:outline-none focus:border-emerald-500/50 focus:ring-2 focus:ring-emerald-500/20 transition-all"
                />
              </div>
              <button
                type="submit"
                className="w-full bg-gradient-to-r from-emerald-600 to-emerald-700 hover:from-emerald-700 hover:to-emerald-800 text-white rounded-xl py-3 font-medium transition-all shadow-lg shadow-emerald-500/20"
              >
                Sign In
              </button>
            </form>
          </div>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="size-full bg-gradient-to-br from-zinc-950 via-zinc-900 to-zinc-950 overflow-auto">
      <Toaster position="top-right" theme="dark" />

      <div className="max-w-[1920px] mx-auto p-6">
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-3">
              <div className="bg-gradient-to-br from-emerald-500 to-emerald-600 p-3 rounded-2xl">
                <Shield className="w-8 h-8 text-white" />
              </div>
              <div>
                <h1 className="text-3xl font-semibold text-white">FraudLens AI</h1>
                <p className="text-zinc-400">Real-time fraud detection & monitoring</p>
              </div>
            </div>
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 bg-emerald-500 rounded-full animate-pulse" />
                <span className="text-emerald-400 text-sm">Live</span>
              </div>
              <button
                onClick={() => fetchTransactions(true)}
                disabled={isApiLoading || isImportLoading}
                className="bg-zinc-800/50 hover:bg-zinc-800 border border-zinc-700/50 hover:border-zinc-600 text-zinc-300 hover:text-white rounded-xl px-4 py-2.5 transition-all flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <RefreshCw className={`w-4 h-4 ${(isApiLoading || isImportLoading) ? 'animate-spin' : ''}`} />
                <span>Refresh</span>
              </button>
              <button
                onClick={handleClearData}
                disabled={isApiLoading || isImportLoading}
                className="bg-zinc-800/50 hover:bg-zinc-800 border border-zinc-700/50 hover:border-zinc-600 text-zinc-300 hover:text-white rounded-xl px-4 py-2.5 transition-all flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <Trash2 className="w-4 h-4" />
                <span>Clear Data</span>
              </button>
              <button
                onClick={handleSignOut}
                className="bg-zinc-800/50 hover:bg-zinc-800 border border-zinc-700/50 hover:border-zinc-600 text-zinc-300 hover:text-white rounded-xl px-4 py-2.5 transition-all flex items-center gap-2"
              >
                <LogOut className="w-4 h-4" />
                <span>Sign Out</span>
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <KPICard
              label="Total Transactions Today"
              value={stats.total}
              icon={Activity}
              trend="+12.5% from yesterday"
              trendPositive
            />
            <KPICard
              label="Flagged Transactions"
              value={stats.flagged}
              icon={AlertTriangle}
              trend={`${((stats.flagged / stats.total) * 100).toFixed(1)}% of total`}
              trendPositive={false}
            />
            <KPICard
              label="Suspicious Activity"
              value={stats.suspicious}
              icon={TrendingUp}
              trend={`${((stats.suspicious / stats.total) * 100).toFixed(1)}% of total`}
              trendPositive={false}
            />
            <KPICard
              label="Risk Exposure"
              value={`PKR ${(stats.totalRisk / 1000000).toFixed(2)}M`}
              icon={DollarSign}
              trend="-8.3% from yesterday"
              trendPositive
            />
          </div>
        </motion.div>

        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          <div className="lg:col-span-1">
            <FilterSidebar
              searchTerm={searchTerm}
              onSearchChange={setSearchTerm}
              selectedChannel={selectedChannel}
              onChannelChange={setSelectedChannel}
              selectedStatus={selectedStatus}
              onStatusChange={setSelectedStatus}
            />
          </div>

          <div className="lg:col-span-3 space-y-4">
            <DataImport onImport={handleImport} onLoadingChange={setIsImportLoading} />

            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold text-white">Imported Transaction Feed</h2>
              <span className="text-zinc-400 text-sm">
                Showing {filteredTransactions.length === 0 ? 0 : pageStartIndex + 1}-
                {Math.min(pageEndIndex, filteredTransactions.length)} of {filteredTransactions.length}
              </span>
            </div>
            {(isApiLoading || isImportLoading) && (
              <div className="mb-4 bg-zinc-900/60 border border-zinc-800/70 rounded-xl p-3 flex items-center gap-2 text-zinc-300">
                <Loader2 className="w-4 h-4 animate-spin text-emerald-400" />
                <span className="text-sm">
                  {isImportLoading ? 'Processing imported data...' : 'Loading latest transactions...'}
                </span>
              </div>
            )}
            <div className="space-y-3 max-h-[800px] overflow-y-auto pr-2 custom-scrollbar">
              {paginatedTransactions.length > 0 ? (
                paginatedTransactions.map((transaction) => (
                  <TransactionRow
                    key={transaction.id}
                    transaction={transaction}
                    onClick={() => setSelectedTransaction(transaction)}
                  />
                ))
              ) : (
                <div className="bg-zinc-900/50 rounded-xl p-8 border border-zinc-800/50 text-center">
                  <Inbox className="w-10 h-10 text-zinc-500 mx-auto mb-3" />
                  <h3 className="text-white font-medium mb-1">No data found</h3>
                  <p className="text-zinc-400 text-sm">
                    {hasLoadedData
                      ? 'No transactions match the current filters or the data has been cleared.'
                      : 'Loading transaction feed. You can also import CSV or JSON data.'}
                  </p>
                </div>
              )}
            </div>
            {filteredTransactions.length > 0 && (
              <div className="flex items-center justify-between pt-2">
                <span className="text-zinc-500 text-xs">
                  Page {safePage} of {totalPages}
                </span>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setPage((prev) => Math.max(1, prev - 1))}
                    disabled={safePage === 1}
                    className="bg-zinc-800/60 hover:bg-zinc-700 text-zinc-200 text-xs px-3 py-1.5 rounded-md disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                  >
                    Previous
                  </button>
                  <button
                    onClick={() => setPage((prev) => Math.min(totalPages, prev + 1))}
                    disabled={safePage === totalPages}
                    className="bg-zinc-800/60 hover:bg-zinc-700 text-zinc-200 text-xs px-3 py-1.5 rounded-md disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                  >
                    Next
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      <TransactionModal
        transaction={selectedTransaction}
        onClose={() => setSelectedTransaction(null)}
        onReview={handleReview}
        onEscalate={handleEscalate}
      />
    </div>
  );
}