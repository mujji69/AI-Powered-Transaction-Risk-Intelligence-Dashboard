import { Search, Filter, Calendar, CreditCard, MapPin } from 'lucide-react';
import { Channel } from '../utils/mockData';

interface FilterSidebarProps {
  searchTerm: string;
  onSearchChange: (value: string) => void;
  selectedChannel: Channel | 'all';
  onChannelChange: (channel: Channel | 'all') => void;
  selectedStatus: 'all' | 'normal' | 'suspicious' | 'flagged';
  onStatusChange: (status: 'all' | 'normal' | 'suspicious' | 'flagged') => void;
}

export function FilterSidebar({
  searchTerm,
  onSearchChange,
  selectedChannel,
  onChannelChange,
  selectedStatus,
  onStatusChange,
}: FilterSidebarProps) {
  const channels: (Channel | 'all')[] = ['all', 'ATM', 'Online', 'Mobile', 'POS', 'Branch'];
  const statuses: ('all' | 'normal' | 'suspicious' | 'flagged')[] = ['all', 'normal', 'suspicious', 'flagged'];

  return (
    <div className="bg-gradient-to-br from-zinc-900 to-zinc-950 rounded-2xl p-6 border border-zinc-800/50 h-fit sticky top-6">
      <div className="flex items-center gap-2 mb-6">
        <Filter className="w-5 h-5 text-zinc-400" />
        <h3 className="text-white font-semibold">Filters</h3>
      </div>

      <div className="space-y-6">
        <div>
          <label className="text-zinc-400 text-sm mb-2 block">Search</label>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-zinc-500" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => onSearchChange(e.target.value)}
              placeholder="Account ID or Device ID..."
              className="w-full bg-zinc-800/50 border border-zinc-700/50 rounded-xl pl-10 pr-4 py-2.5 text-white placeholder-zinc-500 focus:outline-none focus:border-zinc-600 focus:ring-2 focus:ring-zinc-600/20 transition-all"
            />
          </div>
        </div>

        <div>
          <label className="text-zinc-400 text-sm mb-2 block flex items-center gap-2">
            <CreditCard className="w-4 h-4" />
            Channel
          </label>
          <div className="space-y-2">
            {channels.map((channel) => (
              <button
                key={channel}
                onClick={() => onChannelChange(channel)}
                className={`w-full text-left px-3 py-2 rounded-lg transition-all ${
                  selectedChannel === channel
                    ? 'bg-zinc-700 text-white'
                    : 'text-zinc-400 hover:bg-zinc-800/50 hover:text-white'
                }`}
              >
                {channel === 'all' ? 'All Channels' : channel}
              </button>
            ))}
          </div>
        </div>

        <div>
          <label className="text-zinc-400 text-sm mb-2 block">Status</label>
          <div className="space-y-2">
            {statuses.map((status) => (
              <button
                key={status}
                onClick={() => onStatusChange(status)}
                className={`w-full text-left px-3 py-2 rounded-lg transition-all capitalize ${
                  selectedStatus === status
                    ? 'bg-zinc-700 text-white'
                    : 'text-zinc-400 hover:bg-zinc-800/50 hover:text-white'
                }`}
              >
                {status === 'all' ? 'All Status' : status}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
