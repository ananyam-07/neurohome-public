import React from 'react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip } from 'recharts';

interface EEGChartProps {
  data: { time: number; val: number }[];
  height?: number;
  title?: string;
}

export const EEGChart: React.FC<EEGChartProps> = ({
  data,
  height = 200,
  title = 'REAL-TIME EEG WAVEFORM (µV)',
}) => {
  return (
    <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-4 flex flex-col">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-semibold tracking-wider text-slate-400 uppercase">{title}</span>
        <span className="text-[10px] text-cyan-400 font-mono">256 Hz Streaming</span>
      </div>
      <div style={{ width: '100%', height }}>
        <ResponsiveContainer>
          <LineChart data={data}>
            <XAxis dataKey="time" hide />
            <YAxis
              domain={[-60, 60]}
              tick={{ fontSize: 10, fill: '#64748B' }}
              stroke="#334155"
              width={35}
            />
            <Tooltip
              content={({ payload }) => {
                if (payload && payload.length) {
                  return (
                    <div className="bg-slate-900 border border-slate-700 p-1.5 rounded text-[11px] font-mono text-cyan-400">
                      {payload[0].value} µV
                    </div>
                  );
                }
                return null;
              }}
            />
            <Line
              type="monotone"
              dataKey="val"
              stroke="#00D4FF"
              strokeWidth={1.5}
              dot={false}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
