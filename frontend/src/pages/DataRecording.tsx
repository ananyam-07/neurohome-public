import React, { useState, useEffect } from 'react';
import { useApp } from '../context/AppContext';
import { startRecording, stopRecording, listRecordings, deleteRecording } from '../services/api';
import { Disc, Play, Square, Trash2, Download, CheckCircle, FileText } from 'lucide-react';

export const DataRecording: React.FC = () => {
  const { status, refreshStatus } = useApp();
  const [sessionName, setSessionName] = useState('Experiment_Run_1');
  const [condition, setCondition] = useState('ALERT');
  const [participantId, setParticipantId] = useState('P001');
  const [recordings, setRecordings] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  const isRecording = status?.recording.is_recording ?? false;

  const loadRecordings = async () => {
    try {
      const res = await listRecordings();
      setRecordings(res.data.sessions || []);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    loadRecordings();
  }, []);

  const handleStart = async () => {
    setLoading(true);
    try {
      await startRecording(sessionName, condition, participantId);
      await refreshStatus();
    } catch (e: any) {
      alert(`Error starting recording: ${e.response?.data?.detail || e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleStop = async () => {
    setLoading(true);
    try {
      await stopRecording();
      await refreshStatus();
      await loadRecordings();
    } catch (e: any) {
      alert(`Error stopping recording: ${e.response?.data?.detail || e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm(`Delete recording ${id}?`)) return;
    try {
      await deleteRecording(id);
      await loadRecordings();
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h2 className="text-xl font-bold text-white tracking-wide flex items-center gap-2">
          <Disc className={isRecording ? 'text-rose-500 animate-spin' : 'text-cyan-400'} />
          <span>SCIENTIFIC EEG DATA RECORDING</span>
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Record continuous raw EEG and extracted spectral features labeled under standardized ALERT and RELAXED experimental conditions.
        </p>
      </div>

      {/* Recording Setup Card */}
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-4">
        <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
          New Recording Session Setup
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="text-[11px] font-semibold text-slate-400 uppercase block mb-1">
              Session Name
            </label>
            <input
              type="text"
              value={sessionName}
              onChange={(e) => setSessionName(e.target.value)}
              disabled={isRecording}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white focus:border-cyan-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="text-[11px] font-semibold text-slate-400 uppercase block mb-1">
              Participant ID
            </label>
            <input
              type="text"
              value={participantId}
              onChange={(e) => setParticipantId(e.target.value)}
              disabled={isRecording}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white focus:border-cyan-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="text-[11px] font-semibold text-slate-400 uppercase block mb-1">
              Experimental Condition
            </label>
            <select
              value={condition}
              onChange={(e) => setCondition(e.target.value)}
              disabled={isRecording}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white focus:border-cyan-500 focus:outline-none"
            >
              <option value="ALERT">ALERT (Concentration / Attention Task)</option>
              <option value="RELAXED">RELAXED (Quiet / Eyes Open Rest)</option>
              <option value="BASELINE_OPEN">BASELINE (Eyes Open)</option>
              <option value="BASELINE_CLOSED">BASELINE (Eyes Closed)</option>
            </select>
          </div>
        </div>

        {/* Live Recording Status Readout */}
        {isRecording && (
          <div className="p-4 bg-rose-500/10 border border-rose-500/30 rounded-lg flex items-center justify-between text-xs text-rose-300 font-mono animate-pulse">
            <span className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-rose-500" />
              RECORDING IN PROGRESS: [{status?.recording.session?.session_id}]
            </span>
            <span>Raw Samples: {status?.recording.session?.raw_samples_count ?? 0}</span>
          </div>
        )}

        <div className="pt-2">
          {!isRecording ? (
            <button
              onClick={handleStart}
              disabled={loading}
              className="px-6 py-2.5 bg-rose-600 hover:bg-rose-500 text-white font-semibold rounded-lg text-xs tracking-wider uppercase flex items-center gap-2 shadow-lg shadow-rose-600/20"
            >
              <Play size={14} /> Start Recording Session
            </button>
          ) : (
            <button
              onClick={handleStop}
              disabled={loading}
              className="px-6 py-2.5 bg-slate-800 hover:bg-slate-700 text-white font-semibold rounded-lg text-xs tracking-wider uppercase flex items-center gap-2 border border-slate-600"
            >
              <Square size={14} /> Stop & Save Session
            </button>
          )}
        </div>
      </div>

      {/* Saved Sessions History Table */}
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-3">
        <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
          Recorded Sessions History
        </h3>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead className="bg-slate-900/80 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="p-3">Session ID</th>
                <th className="p-3">Condition</th>
                <th className="p-3">Duration</th>
                <th className="p-3">Raw Samples</th>
                <th className="p-3">Features</th>
                <th className="p-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800 text-slate-300">
              {recordings.length === 0 ? (
                <tr>
                  <td colSpan={6} className="p-4 text-center text-slate-500 font-sans">
                    No recordings saved yet. Run an ALERT or RELAXED session above.
                  </td>
                </tr>
              ) : (
                recordings.map((r, i) => (
                  <tr key={i} className="hover:bg-slate-800/40">
                    <td className="p-3 font-semibold text-white">{r.session_id}</td>
                    <td className="p-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        r.condition === 'ALERT' ? 'bg-cyan-500/20 text-cyan-300' : 'bg-purple-500/20 text-purple-300'
                      }`}>
                        {r.condition}
                      </span>
                    </td>
                    <td className="p-3">{r.duration_seconds}s</td>
                    <td className="p-3">{r.raw_samples_count}</td>
                    <td className="p-3">{r.processed_samples_count}</td>
                    <td className="p-3 text-right">
                      <button
                        onClick={() => handleDelete(r.session_id)}
                        className="p-1.5 text-rose-400 hover:text-rose-300"
                        title="Delete session"
                      >
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
