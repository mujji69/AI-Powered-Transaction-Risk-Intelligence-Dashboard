import { motion } from 'motion/react';
import { AlertTriangle, Clock, TrendingUp } from 'lucide-react';

interface AlertCardProps {
  icon: string;
  reason: string;
  count: number;
  status: 'flagged' | 'suspicious';
}

export function AlertCard({ icon, reason, count, status }: AlertCardProps) {
  const statusColors = {
    flagged: 'border-rose-500/30 bg-rose-500/5',
    suspicious: 'border-amber-500/30 bg-amber-500/5',
  };

  const iconColors = {
    flagged: 'text-rose-400',
    suspicious: 'text-amber-400',
  };

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      className={`rounded-xl p-4 border ${statusColors[status]} hover:scale-105 transition-transform cursor-pointer`}
    >
      <div className="flex items-start gap-3">
        <div className="text-2xl">{icon}</div>
        <div className="flex-1">
          <p className="text-white text-sm mb-1">{reason}</p>
          <p className={`text-xs ${iconColors[status]}`}>{count} occurrences</p>
        </div>
        {status === 'flagged' && (
          <AlertTriangle className="w-4 h-4 text-rose-400" />
        )}
        {status === 'suspicious' && (
          <Clock className="w-4 h-4 text-amber-400" />
        )}
      </div>
    </motion.div>
  );
}
