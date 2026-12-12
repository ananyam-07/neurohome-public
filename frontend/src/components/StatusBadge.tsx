import React from 'react';

interface StatusBadgeProps {
  label: string;
  status: 'online' | 'offline' | 'active' | 'alert' | 'relaxed' | 'warning';
  subtext?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ label, status, subtext }) => {
  const getColors = () => {
    switch (status) {
      case 'online':
      case 'active':
        return 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30';
      case 'alert':
        return 'bg-cyan-500/10 text-cyan-400 border-cyan-500/30';
      case 'relaxed':
        return 'bg-purple-500/10 text-purple-400 border-purple-500/30';
      case 'warning':
        return 'bg-amber-500/10 text-amber-400 border-amber-500/30';
      case 'offline':
      default:
        return 'bg-rose-500/10 text-rose-400 border-rose-500/30';
    }
  };

  const getDotColor = () => {
    switch (status) {
      case 'online':
      case 'active':
        return 'bg-emerald-400';
      case 'alert':
        return 'bg-cyan-400';
      case 'relaxed':
        return 'bg-purple-400';
      case 'warning':
        return 'bg-amber-400';
      case 'offline':
      default:
        return 'bg-rose-400';
    }
  };

  return (
    <div className={`inline-flex items-center gap-2 px-3 py-1 rounded-full border text-xs font-medium tracking-wide ${getColors()}`}>
      <span className={`w-2 h-2 rounded-full ${getDotColor()} animate-pulse`} />
      <span>{label}</span>
      {subtext && <span className="opacity-60 text-[10px] ml-1">({subtext})</span>}
    </div>
  );
};
