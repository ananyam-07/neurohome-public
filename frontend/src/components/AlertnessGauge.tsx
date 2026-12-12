import React from 'react';

interface AlertnessGaugeProps {
  score: number;      // 0 - 100
  threshold: number;  // 0 - 100
  state: 'ALERT' | 'RELAXED';
  size?: number;
}

export const AlertnessGauge: React.FC<AlertnessGaugeProps> = ({
  score,
  threshold,
  state,
  size = 200,
}) => {
  const radius = 70;
  const circumference = Math.PI * radius; // Half-circle
  const strokeDashoffset = circumference - (score / 100) * circumference;

  const isAlert = state === 'ALERT';

  return (
    <div className="flex flex-col items-center justify-center p-4 bg-[#0F172A] border border-slate-800 rounded-xl">
      <span className="text-xs font-semibold tracking-wider text-slate-400 uppercase mb-2">
        ALERTNESS INDEX GAUGE
      </span>

      <div className="relative flex items-center justify-center" style={{ width: size, height: size * 0.65 }}>
        <svg viewBox="0 0 180 110" className="w-full h-full overflow-visible">
          {/* Gauge Background Track */}
          <path
            d="M 20 90 A 70 70 0 0 1 160 90"
            fill="none"
            stroke="#1E293B"
            strokeWidth="14"
            strokeLinecap="round"
          />

          {/* Gauge Value Track */}
          <path
            d="M 20 90 A 70 70 0 0 1 160 90"
            fill="none"
            stroke={isAlert ? '#00D4FF' : '#8B5CF6'}
            strokeWidth="14"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            strokeLinecap="round"
            className="transition-all duration-500 ease-out"
          />

          {/* Threshold Tick Marker */}
          {(() => {
            const angleRad = Math.PI - (threshold / 100) * Math.PI;
            const x1 = 90 + 60 * Math.cos(angleRad);
            const y1 = 90 - 60 * Math.sin(angleRad);
            const x2 = 90 + 80 * Math.cos(angleRad);
            const y2 = 90 - 80 * Math.sin(angleRad);
            return (
              <line
                x1={x1}
                y1={y1}
                x2={x2}
                y2={y2}
                stroke="#FFB300"
                strokeWidth="3"
                strokeDasharray="2,2"
              />
            );
          })()}
        </svg>

        {/* Center Readout */}
        <div className="absolute bottom-2 flex flex-col items-center">
          <span className="text-3xl font-extrabold font-mono text-white tracking-tight">
            {Math.round(score)}%
          </span>
          <span className={`text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded ${
            isAlert ? 'bg-cyan-500/20 text-cyan-300' : 'bg-purple-500/20 text-purple-300'
          }`}>
            {state}
          </span>
        </div>
      </div>

      <div className="flex items-center justify-between w-full text-[11px] text-slate-400 mt-2 px-4 border-t border-slate-800/80 pt-2 font-mono">
        <span>Relaxed (0%)</span>
        <span className="text-amber-400">Threshold: {threshold}%</span>
        <span>Alert (100%)</span>
      </div>
    </div>
  );
};
