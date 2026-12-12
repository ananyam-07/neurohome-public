import React from 'react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell } from 'recharts';
import { EEGFeatures } from '../types';

interface PowerBandChartProps {
  features: EEGFeatures | null;
  height?: number;
}

export const PowerBandChart: React.FC<PowerBandChartProps> = ({ features, height = 220 }) => {
  const data = [
    { name: 'Delta (0.5-4Hz)', power: features ? features.delta_power : 0, color: '#8B5CF6' },
    { name: 'Theta (4-8Hz)', power: features ? features.theta_power : 0, color: '#3B82F6' },
    { name: 'Alpha (8-13Hz)', power: features ? features.alpha_power : 0, color: '#06B6D4' },
    { name: 'Beta (13-30Hz)', power: features ? features.beta_power : 0, color: '#10B981' },
  ];

  return (
    <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-4 flex flex-col">
      <div className="flex items-center justify-between mb-3">
        <span className="text-xs font-semibold tracking-wider text-slate-400 uppercase">
          EEG SPECTRAL POWER BANDS (µV²)
        </span>
        <span className="text-[10px] text-purple-400 font-mono">Welch PSD</span>
      </div>
      <div style={{ width: '100%', height }}>
        <ResponsiveContainer>
          <BarChart data={data} layout="vertical" margin={{ top: 5, right: 30, left: 40, bottom: 5 }}>
            <XAxis type="number" stroke="#334155" tick={{ fill: '#64748B', fontSize: 10 }} />
            <YAxis
              type="category"
              dataKey="name"
              stroke="#334155"
              tick={{ fill: '#94A3B8', fontSize: 11 }}
              width={100}
            />
            <Tooltip
              content={({ payload }) => {
                if (payload && payload.length) {
                  return (
                    <div className="bg-slate-900 border border-slate-700 p-2 rounded text-xs font-mono text-white">
                      {payload[0].payload.name}: <strong>{payload[0].value} µV²</strong>
                    </div>
                  );
                }
                return null;
              }}
            />
            <Bar dataKey="power" radius={[0, 4, 4, 0]}>
              {data.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={entry.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
