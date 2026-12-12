import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { setDemoProfile } from '../services/api';
import { Sparkles, Repeat, Brain, Coffee } from 'lucide-react';

export const DemoControls: React.FC = () => {
  const { status, refreshStatus } = useApp();
  const [updating, setUpdating] = useState(false);

  if (status?.headset.mode !== 'demo' || !status?.headset.connected) {
    return null;
  }

  const active = status?.headset.demo_profile || 'auto_cycle';

  const handleSelect = async (profile: 'auto_cycle' | 'relaxed' | 'alert') => {
    setUpdating(true);
    try {
      await setDemoProfile(profile);
      await refreshStatus();
    } catch (e) {
      console.error(e);
    } finally {
      setUpdating(false);
    }
  };

  return (
    <div className="bg-amber-500/10 border border-amber-500/30 rounded-xl p-4 flex flex-col md:flex-row items-start md:items-center justify-between gap-3">
      <div className="flex items-start gap-2.5">
        <Sparkles className="text-amber-400 shrink-0 mt-0.5" size={18} />
        <div>
          <span className="text-xs font-bold text-amber-300 uppercase tracking-wider block">
            Synthetic EEG Demo Simulator Active (Not Real Headset Data)
          </span>
          <span className="text-[11px] text-amber-200/80">
            Modulates synthetic 10 Hz Alpha &amp; 20 Hz Beta amplitudes through the real DSP, ML, and NOT-gate toggle pipeline.
          </span>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2 shrink-0">
        <button
          onClick={() => handleSelect('auto_cycle')}
          disabled={updating}
          className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition ${
            active === 'auto_cycle'
              ? 'bg-cyan-500 text-slate-950 shadow'
              : 'bg-slate-900 text-slate-300 hover:bg-slate-800 border border-slate-700'
          }`}
        >
          <Repeat size={13} /> Auto Cycle (8s/8s)
        </button>
        <button
          onClick={() => handleSelect('relaxed')}
          disabled={updating}
          className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition ${
            active === 'relaxed'
              ? 'bg-purple-500 text-white shadow'
              : 'bg-slate-900 text-slate-300 hover:bg-slate-800 border border-slate-700'
          }`}
        >
          <Coffee size={13} /> Simulate RELAXED
        </button>
        <button
          onClick={() => handleSelect('alert')}
          disabled={updating}
          className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition ${
            active === 'alert'
              ? 'bg-amber-400 text-slate-950 shadow'
              : 'bg-slate-900 text-slate-300 hover:bg-slate-800 border border-slate-700'
          }`}
        >
          <Brain size={13} /> Simulate ALERT
        </button>
      </div>
    </div>
  );
};
