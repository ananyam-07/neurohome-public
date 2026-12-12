import React, { useState, useEffect, useRef } from 'react';
import { getLogs } from '../services/api';
import { Terminal, RefreshCw, Download } from 'lucide-react';
import { SystemLog } from '../types';

export const SystemLogs: React.FC = () => {
  const [logs, setLogs] = useState<SystemLog[]>([]);
  const [level, setLevel] = useState<string>('ALL');
  const [autoScroll, setAutoScroll] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const boxRef = useRef<HTMLDivElement | null>(null);

  const fetchLogs = async () => {
    try {
      const res = await getLogs(200, level);
      setLogs(res.data.logs || []);
      setError(null);
    } catch (e: any) {
      setError(`Unable to fetch logs: ${e.message}`);
    }
  };

  useEffect(() => {
    fetchLogs();
    const interval = setInterval(fetchLogs, 2500);
    return () => clearInterval(interval);
  }, [level]);

  useEffect(() => {
    if (autoScroll && boxRef.current) {
      boxRef.current.scrollTop = boxRef.current.scrollHeight;
    }
  }, [logs, autoScroll]);

  const handleExport = () => {
    const dataStr = 'data:text/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(logs, null, 2));
    const dlAnchor = document.createElement('a');
    dlAnchor.setAttribute('href', dataStr);
    dlAnchor.setAttribute('download', `neurohome_logs_${Date.now()}.json`);
    dlAnchor.click();
  };

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white tracking-wide flex items-center gap-2">
            <Terminal className="text-cyan-400" />
            <span>NEUROHOME REAL-TIME SYSTEM LOGS</span>
            <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-800 text-cyan-300">
              {logs.length}
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Audit trail of Bluetooth connections, sample buffers, classification triggers, and relay actuations.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <label className="flex items-center gap-1.5 text-xs text-slate-400 cursor-pointer">
            <input
              type="checkbox"
              checked={autoScroll}
              onChange={(e) => setAutoScroll(e.target.checked)}
              className="accent-cyan-400"
            />
            Auto-scroll
          </label>
          <select
            value={level}
            onChange={(e) => setLevel(e.target.value)}
            className="bg-slate-900 border border-slate-700 text-xs text-white rounded-lg px-3 py-1.5"
          >
            <option value="ALL">All Levels</option>
            <option value="INFO">INFO</option>
            <option value="WARNING">WARNING</option>
            <option value="ERROR">ERROR</option>
          </select>
          <button
            onClick={fetchLogs}
            className="p-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs"
            title="Refresh"
          >
            <RefreshCw size={14} />
          </button>
          <button
            onClick={handleExport}
            className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-cyan-300 rounded-lg text-xs flex items-center gap-1.5"
          >
            <Download size={14} /> Export Logs
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/40 text-rose-300 text-xs font-mono">
          {error}
        </div>
      )}

      <div
        ref={boxRef}
        className="bg-[#080E1A] border border-slate-800 rounded-xl p-4 font-mono text-xs h-[500px] overflow-y-auto space-y-1.5 text-slate-300"
      >
        {logs.length === 0 ? (
          <div className="text-slate-600">No logs found matching filter.</div>
        ) : (
          logs.map((l, i) => {
            const levelColor =
              l.level === 'ERROR'
                ? 'text-rose-400'
                : l.level === 'WARNING'
                ? 'text-amber-400'
                : 'text-cyan-400';
            return (
              <div key={i} className="flex items-start gap-2 leading-relaxed hover:bg-slate-900/60 p-0.5 rounded">
                <span className="text-slate-500 shrink-0">[{new Date(l.timestamp).toLocaleTimeString()}]</span>
                <span className={`font-bold shrink-0 ${levelColor}`}>[{l.level}]</span>
                <span className="text-slate-200">{l.message}</span>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
