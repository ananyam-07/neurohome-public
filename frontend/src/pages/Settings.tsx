import React, { useState, useEffect } from 'react';
import { useApp } from '../context/AppContext';
import { updateThresholdSettings } from '../services/api';
import { Settings as SettingsIcon, Save, Sliders } from 'lucide-react';

export const Settings: React.FC = () => {
  const { status, refreshStatus } = useApp();
  const [threshold, setThreshold] = useState(65);
  const [hysteresis, setHysteresis] = useState(5);
  const [confirmWindows, setConfirmWindows] = useState(2);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [isError, setIsError] = useState(false);
  const [initialized, setInitialized] = useState(false);

  useEffect(() => {
    if (status?.threshold && !initialized) {
      setThreshold(status.threshold.threshold);
      setHysteresis(status.threshold.hysteresis);
      setConfirmWindows(status.threshold.confirm_windows);
      setInitialized(true);
    }
  }, [status, initialized]);

  const handleSave = async () => {
    setSaving(true);
    setMessage(null);
    setIsError(false);
    try {
      await updateThresholdSettings({ threshold, hysteresis, confirm_windows: confirmWindows });
      await refreshStatus();
      setMessage(`Settings saved: Threshold ${threshold}%, Hysteresis ${hysteresis}%, Confirm ${confirmWindows} windows.`);
    } catch (e: any) {
      setIsError(true);
      setMessage(`Error saving settings: ${e.response?.data?.detail || e.message}`);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h2 className="text-xl font-bold text-white tracking-wide flex items-center gap-2">
          <SettingsIcon className="text-cyan-400" />
          <span>SYSTEM SETTINGS &amp; CONFIGURATION</span>
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Adjust alertness thresholds, hysteresis margins, and confirmation windows.
        </p>
      </div>

      {message && (
        <div className={`p-3 rounded-lg text-xs font-mono border ${
          isError
            ? 'bg-rose-500/10 border-rose-500/40 text-rose-300'
            : 'bg-slate-900 border-cyan-500/30 text-cyan-300'
        }`}>
          {message}
        </div>
      )}

      <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-5">
        <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
          <Sliders size={16} className="text-cyan-400" />
          Threshold &amp; State Transition Parameters
        </h3>

        <div className="space-y-4">
          <div>
            <div className="flex justify-between text-xs mb-1">
              <span className="text-slate-400 font-semibold">Alertness Cutoff Threshold (%):</span>
              <span className="text-cyan-400 font-bold font-mono">{threshold}%</span>
            </div>
            <input
              type="range"
              min="20"
              max="90"
              value={threshold}
              onChange={(e) => setThreshold(Number(e.target.value))}
              className="w-full accent-cyan-400 h-2 bg-slate-800 rounded-lg cursor-pointer"
            />
            <p className="text-[11px] text-slate-500 mt-0.5">
              Alertness score required to trigger the ALERT state.
            </p>
          </div>

          <div>
            <div className="flex justify-between text-xs mb-1">
              <span className="text-slate-400 font-semibold">Hysteresis Margin (%):</span>
              <span className="text-purple-400 font-bold font-mono">{hysteresis}%</span>
            </div>
            <input
              type="range"
              min="1"
              max="15"
              value={hysteresis}
              onChange={(e) => setHysteresis(Number(e.target.value))}
              className="w-full accent-purple-400 h-2 bg-slate-800 rounded-lg cursor-pointer"
            />
            <p className="text-[11px] text-slate-500 mt-0.5">
              Score must fall below ({Math.max(0, threshold - hysteresis)}%) before reverting to RELAXED. Prevents rapid chatter.
            </p>
          </div>

          <div>
            <div className="flex justify-between text-xs mb-1">
              <span className="text-slate-400 font-semibold">Consecutive Window Confirmation:</span>
              <span className="text-amber-400 font-bold font-mono">{confirmWindows} windows (~{confirmWindows * 240}ms)</span>
            </div>
            <input
              type="range"
              min="1"
              max="5"
              value={confirmWindows}
              onChange={(e) => setConfirmWindows(Number(e.target.value))}
              className="w-full accent-amber-400 h-2 bg-slate-800 rounded-lg cursor-pointer"
            />
            <p className="text-[11px] text-slate-500 mt-0.5">
              Number of consecutive classification epochs required before declaring a stable mental state change.
            </p>
          </div>
        </div>

        <div className="pt-2 border-t border-slate-800">
          <button
            onClick={handleSave}
            disabled={saving}
            className="px-6 py-2.5 bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-white font-semibold rounded-lg text-xs tracking-wider uppercase flex items-center gap-2 shadow-lg shadow-cyan-500/20"
          >
            <Save size={14} /> {saving ? 'Saving...' : 'Save Configuration'}
          </button>
        </div>
      </div>
    </div>
  );
};
