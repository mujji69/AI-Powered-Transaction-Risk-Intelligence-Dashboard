import { motion } from 'motion/react';
import { LucideIcon } from 'lucide-react';

interface KPICardProps {
  label: string;
  value: string | number;
  icon: LucideIcon;
  trend?: string;
  trendPositive?: boolean;
}

export function KPICard({ label, value, icon: Icon, trend, trendPositive }: KPICardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-gradient-to-br from-zinc-900 to-zinc-950 rounded-2xl p-6 border border-zinc-800/50 hover:border-zinc-700/50 transition-all"
    >
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <p className="text-zinc-400 text-sm mb-2">{label}</p>
          <p className="text-3xl font-semibold text-white mb-1">{value}</p>
          {trend && (
            <p className={`text-sm ${trendPositive ? 'text-emerald-400' : 'text-rose-400'}`}>
              {trend}
            </p>
          )}
        </div>
        <div className="bg-zinc-800/50 p-3 rounded-xl">
          <Icon className="w-6 h-6 text-zinc-400" />
        </div>
      </div>
    </motion.div>
  );
}
