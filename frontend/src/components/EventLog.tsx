import React from 'react';
import { BulbEvent } from '../types';

interface EventLogProps {
  events: BulbEvent[];
  maxItems?: number;
}

export const EventLog: React.FC<EventLogProps> = ({ events, maxItems = 10 }) => {
  const displayEvents = events.slice(0, maxItems);

  return (
    <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-4 flex flex-col h-full">
      <div className="flex items-center justify-between mb-3 border-b border-slate-800 pb-2">
        <span className="text-xs font-semibold tracking-wider text-slate-400 uppercase">
          EDGE-TRIGGERED APPLIANCE EVENT LOG
        </span>
        <span className="text-[10px] text-cyan-400 font-mono">NOT-Gate Logic</span>
      </div>

      <div className="overflow-y-auto space-y-2 flex-1 pr-1 font-mono text-xs max-h-60">
        {displayEvents.length === 0 ? (
          <div className="text-center text-slate-500 py-6 text-xs font-sans">
            No events recorded yet. Connect headset and transition to ALERT state.
          </div>
        ) : (
          displayEvents.map((evt, idx) => (
            <div
              key={idx}
              className="flex items-center justify-between p-2.5 rounded-lg bg-slate-900/80 border border-slate-800/80 hover:border-slate-700 transition-colors"
            >
              <div className="flex items-center gap-2">
                <span className="text-slate-500 text-[10px]">#{evt.event_num}</span>
                <span className="text-slate-300 font-medium">{evt.action}</span>
              </div>
              <div className="flex items-center gap-3">
                <span
                  className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                    evt.bulb_state === 'ON'
                      ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                      : 'bg-slate-800 text-slate-400'
                  }`}
                >
                  {evt.bulb_state}
                </span>
                <span className="text-slate-500 text-[10px]">
                  {new Date(evt.timestamp).toLocaleTimeString()}
                </span>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
