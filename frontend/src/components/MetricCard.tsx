import React from 'react';

interface MetricCardProps {
  title: string;
  value: string | number;
  unit?: string;
  subtext?: string;
  icon?: React.ReactNode;
  trend?: 'up' | 'down' | 'neutral';
  color?: 'cyan' | 'purple' | 'green' | 'amber' | 'blue';
}

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  unit,
  subtext,
  icon,
  color = 'cyan',
}) => {
  const colorMap = {
    cyan: 'border-cyan-500/20 text-cyan-400 group-hover:border-cyan-500/40',
    purple: 'border-purple-500/20 text-purple-400 group-hover:border-purple-500/40',
    green: 'border-emerald-500/20 text-emerald-400 group-hover:border-emerald-500/40',
    amber: 'border-amber-500/20 text-amber-400 group-hover:border-amber-500/40',
    blue: 'border-blue-500/20 text-blue-400 group-hover:border-blue-500/40',
  };

  return (
    <div className={`group bg-[#0F172A] border ${colorMap[color]} rounded-xl p-4 transition-all duration-300 hover:shadow-lg relative overflow-hidden`}>
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-semibold tracking-wider text-slate-400 uppercase">{title}</span>
        {icon && <div className="p-1.5 rounded-lg bg-slate-800/80 text-slate-300">{icon}</div>}
      </div>
      <div className="flex items-baseline gap-1.5">
        <span className="text-2xl font-bold font-mono tracking-tight text-white">{value}</span>
        {unit && <span className="text-xs text-slate-400 font-medium">{unit}</span>}
      </div>
      {subtext && <p className="text-[11px] text-slate-400 mt-1">{subtext}</p>}
    </div>
  );
};
