import React from 'react';
import { motion, AnimatePresence } from 'motion/react';
import { Transaction } from '../utils/mockData';
import { X, Check, AlertTriangle, MapPin, Smartphone, CreditCard } from 'lucide-react';
import { format } from 'date-fns';

interface TransactionModalProps {
  transaction: Transaction | null;
  onClose: () => void;
  onReview: () => void;
  onEscalate: () => void;
}

export function TransactionModal({ transaction, onClose, onReview, onEscalate }: TransactionModalProps) {
  if (!transaction) return null;

  const statusColors = {
    normal: 'text-emerald-400 bg-emerald-500/10',
    suspicious: 'text-amber-400 bg-amber-500/10',
    flagged: 'text-rose-400 bg-rose-500/10',
  };

  const confidenceLabel = (() => {
    if (transaction.status === 'normal') {
      return transaction.confidence >= 75 ? 'High confidence normal' : 'Normal - monitor';
    }
    if (transaction.status === 'suspicious') {
      return transaction.confidence >= 80 ? 'Suspicious - review required' : 'Suspicious - monitor closely';
    }
    return transaction.confidence >= 85 ? 'Flagged - immediate action' : 'Flagged - urgent review';
  })();

  const confidenceLabelStyle = (() => {
    if (transaction.status === 'normal') {
      return transaction.confidence >= 75
        ? 'text-emerald-300 bg-emerald-500/10 border-emerald-500/30'
        : 'text-zinc-300 bg-zinc-700/40 border-zinc-600/50';
    }
    if (transaction.status === 'suspicious') {
      return transaction.confidence >= 80
        ? 'text-amber-300 bg-amber-500/10 border-amber-500/30'
        : 'text-amber-200 bg-amber-500/5 border-amber-600/30';
    }
    return transaction.confidence >= 85
      ? 'text-rose-300 bg-rose-500/10 border-rose-500/30'
      : 'text-rose-200 bg-rose-500/5 border-rose-600/30';
  })();

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={onClose}
          className="absolute inset-0 bg-black/80 backdrop-blur-sm"
        />

        <motion.div
          initial={{ opacity: 0, scale: 0.9, y: 20 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.9, y: 20 }}
          className="relative bg-gradient-to-br from-zinc-900 to-zinc-950 rounded-2xl p-8 max-w-2xl w-full border border-zinc-800 shadow-2xl"
        >
          <button
            onClick={onClose}
            className="absolute top-4 right-4 text-zinc-400 hover:text-white transition-colors"
          >
            <X className="w-6 h-6" />
          </button>

          <div className="mb-6">
            <h2 className="text-2xl font-semibold text-white mb-2">Transaction Details</h2>
            <p className="text-zinc-400 text-sm font-mono">{transaction.id}</p>
          </div>

          <div className="grid grid-cols-2 gap-6 mb-8">
            <div>
              <p className="text-zinc-500 text-sm mb-1">Account ID</p>
              <p className="text-white font-mono">{transaction.accountId}</p>
            </div>
            <div>
              <p className="text-zinc-500 text-sm mb-1">Timestamp</p>
              <p className="text-white">{format(transaction.timestamp, 'PPpp')}</p>
            </div>
            <div>
              <p className="text-zinc-500 text-sm mb-1">Amount</p>
              <p className="text-white text-2xl font-semibold">PKR {transaction.amount.toLocaleString()}</p>
            </div>
            <div>
              <p className="text-zinc-500 text-sm mb-1">Channel</p>
              <div className="flex items-center gap-2">
                <CreditCard className="w-4 h-4 text-zinc-400" />
                <p className="text-white">{transaction.channel}</p>
              </div>
            </div>
            <div>
              <p className="text-zinc-500 text-sm mb-1">Device ID</p>
              <div className="flex items-center gap-2">
                <Smartphone className="w-4 h-4 text-zinc-400" />
                <p className="text-white font-mono text-sm">{transaction.deviceId}</p>
              </div>
            </div>
            <div>
              <p className="text-zinc-500 text-sm mb-1">Location</p>
              <div className="flex items-center gap-2">
                <MapPin className="w-4 h-4 text-zinc-400" />
                <p className="text-white">{transaction.geoTag}</p>
              </div>
            </div>
          </div>

          <div className="bg-zinc-800/30 rounded-xl p-6 mb-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-white font-semibold">AI Analysis</h3>
              <span className={`px-3 py-1 rounded-lg text-sm font-medium ${statusColors[transaction.status]}`}>
                {transaction.status.toUpperCase()}
              </span>
            </div>

            <div className="mb-4">
              <div className="flex items-center justify-between mb-2">
                <p className="text-zinc-400 text-sm">Confidence Score</p>
                <p className="text-white font-semibold">{transaction.confidence.toFixed(1)}%</p>
              </div>
              <div className="w-full bg-zinc-800 rounded-full h-2 overflow-hidden">
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${transaction.confidence}%` }}
                  transition={{ duration: 1, ease: 'easeOut' }}
                  className={`h-full ${
                    transaction.status === 'flagged' ? 'bg-rose-500' :
                    transaction.status === 'suspicious' ? 'bg-amber-500' :
                    'bg-emerald-500'
                  }`}
                />
              </div>
              <div className="mt-3">
                <span className={`inline-flex items-center px-2.5 py-1 rounded-md border text-xs ${confidenceLabelStyle}`}>
                  {confidenceLabel}
                </span>
              </div>
            </div>

            {transaction.flagReason && (
              <div className="flex items-start gap-3 bg-zinc-900/50 rounded-lg p-4">
                <span className="text-2xl text-white drop-shadow-[0_0_2px_rgba(255,255,255,0.9)]">
  {transaction.flagIcon}
</span>
                <div>
                  <p className="text-white font-medium mb-1">Detection Reason</p>
                  <p className="text-zinc-400 text-sm">{transaction.flagReason}</p>
                </div>
              </div>
            )}
          </div>

          <div className="flex gap-3">
            <button
              onClick={onReview}
              className="flex-1 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl py-3 px-4 font-medium flex items-center justify-center gap-2 transition-colors"
            >
              <Check className="w-5 h-5" />
              Mark as Reviewed
            </button>
            <button
              onClick={onEscalate}
              className="flex-1 bg-rose-600 hover:bg-rose-700 text-white rounded-xl py-3 px-4 font-medium flex items-center justify-center gap-2 transition-colors"
            >
              <AlertTriangle className="w-5 h-5" />
              Escalate
            </button>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
