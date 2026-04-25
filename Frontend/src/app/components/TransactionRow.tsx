import React from 'react';
import { motion } from 'motion/react';
import { Transaction } from '../utils/mockData';
import { formatDistanceToNow } from 'date-fns';
import { Shield, AlertTriangle, AlertCircle } from 'lucide-react';

interface TransactionRowProps {
  transaction: Transaction;
  onClick: () => void;
}

export function TransactionRow({ transaction, onClick }: TransactionRowProps) {
  const statusColors = {
    normal: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
    suspicious: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
    flagged: 'bg-rose-500/10 text-rose-400 border-rose-500/30',
  };

  const statusGlow = {
    normal: 'shadow-emerald-500/30',
    suspicious: 'shadow-amber-500/30',
    flagged: 'shadow-rose-500/30',
  };

  const StatusIcon = {
    normal: Shield,
    suspicious: AlertCircle,
    flagged: AlertTriangle,
  };

  const Icon = StatusIcon[transaction.status];
  const rowSignal = (() => {
    if (transaction.status === 'normal') {
      return transaction.confidence >= 75 ? 'Stable' : 'Monitor';
    }
    if (transaction.status === 'suspicious') {
      return 'Review';
    }
    return 'Action';
  })();

  return (
    <motion.div
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      whileHover={{ scale: 1.01 }}
      onClick={onClick}
      className="bg-zinc-900/50 rounded-xl p-4 border border-zinc-800/50 hover:border-zinc-700/50 cursor-pointer transition-all hover:shadow-lg"
    >
      <div className="flex items-center justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-3 mb-2">
            <span className="text-zinc-400 text-sm font-mono">{transaction.accountId}</span>
            <span className="text-zinc-600 text-xs">•</span>
            <span className="text-zinc-500 text-xs">
              {formatDistanceToNow(transaction.timestamp, { addSuffix: true })}
            </span>
            <div className={`px-2.5 py-1 rounded-full border ${statusColors[transaction.status]} ${statusGlow[transaction.status]} shadow-md flex items-center gap-1.5`}>
              <Icon className="w-3 h-3" />
              <span className="text-xs font-medium capitalize">{transaction.status}</span>
            </div>
            <span className="px-2 py-0.5 rounded-md text-[10px] border border-zinc-700/70 bg-zinc-800/70 text-zinc-300">
              {rowSignal}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-zinc-400 text-sm">{transaction.channel}</span>
            <span className="text-zinc-600">•</span>
            <span className="text-zinc-500 text-sm">{transaction.geoTag}</span>
            {transaction.flagReason && (
              <>
                <span className="text-zinc-600">•</span>
                <span className="text-zinc-400 text-xs">{transaction.flagIcon} {transaction.flagReason}</span>
              </>
            )}
          </div>
        </div>

        <div className="flex items-center gap-4">
          <div className="text-right">
            <p className="text-white font-semibold text-lg">
              PKR {transaction.amount.toLocaleString()}
            </p>
            <p className="text-zinc-500 text-xs">{transaction.deviceId}</p>
            <p className="text-zinc-600 text-xs">Confidence: {transaction.confidence.toFixed(0)}%</p>
          </div>
        </div>
      </div>
    </motion.div>
  );
}
