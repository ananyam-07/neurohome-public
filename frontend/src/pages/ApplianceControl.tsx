import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { sendBulbCommand, setControlMode, resetControlCounters } from '../services/api';
import { BulbDisplay } from '../components/BulbDisplay';
import { EventLog } from '../components/EventLog';
import { Lightbulb, Zap, RotateCcw } from 'lucide-react';

export const ApplianceControl: React.FC = () => {
  const { status, refreshStatus } = useApp();
  const [message, setMessage] = useState<string | null>(null);
  const [isError, setIsError] = useState(false);

  const isAuto = status?.bulb.mode !== 'MANUAL';
  const bulbOn = status?.bulb.bulb_state === 'ON';
  const isAlert = status?.threshold.current_state === 'ALERT';

  const handleToggle = async () => {
    setMessage(null);
    setIsError(false);
    try {
      await sendBulbCommand('TOGGLE');
      await refreshStatus();
    } catch (e: any) {
      setIsError(true);
      setMessage(`Failed to toggle bulb: ${e.response?.data?.detail || e.message}`);
    }
  };

  const handleManualCommand = async (cmd: 'ON' | 'OFF') => {
    setMessage(null);
    setIsError(false);
    try {
      const res = await sendBulbCommand(cmd);
      await refreshStatus();
      setMessage(res.data.hardware_confirmed
        ? `Board confirmed: relay ${cmd}.`
        : `On-screen bulb ${cmd} only. No hardware is connected.`);
    } catch (e: any) {
      setIsError(true);
      setMessage(`Command failed: ${e.response?.data?.detail || e.message}`);
    }
  };

  const handleModeChange = async (newMode: 'AUTO' | 'MANUAL') => {
    setMessage(null);
    setIsError(false);
    try {
      await setControlMode(newMode);
      await refreshStatus();
      setMessage(`Control mode switched to ${newMode}.`);
    } catch (e: any) {
      setIsError(true);
      setMessage(`Mode switch failed: ${e.response?.data?.detail || e.message}`);
    }
  };

  const handleReset = async () => {
    setMessage(null);
    setIsError(false);
    try {
      await resetControlCounters();
      await refreshStatus();
      setMessage('Event counters and NOT-gate state reset to OFF.');
    } catch (e: any) {
      setIsError(true);
      setMessage(`Reset failed: ${e.message}`);
    }
  };

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h2 className="text-xl font-bold text-white tracking-wide flex items-center gap-2">
          <Lightbulb className="text-amber-400" />
          <span>SMART APPLIANCE CONTROL (NOT-GATE TOGGLE)</span>
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Edge-triggered alternating bulb actuation. Each transition into ALERT inverts the relay state.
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


      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: Bulb Visualizer & Manual Override */}
        <div className="space-y-4">
          <BulbDisplay
            isOn={bulbOn}
            size="lg"
            showControls={!isAuto}
            onToggle={handleToggle}
          />

          {/* Mode Switcher */}
          <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-4 flex items-center justify-between">
            <div>
              <span className="text-xs font-bold text-white uppercase block">Operation Mode</span>
              <span className="text-[11px] text-slate-400">
                {isAuto ? 'Automatic: Brainwave edge toggles bulb' : 'Manual: Override buttons enabled'}
              </span>
            </div>

            <div className="flex bg-slate-900 p-1 rounded-lg border border-slate-800">
              <button
                onClick={() => handleModeChange('AUTO')}
                className={`px-3 py-1.5 rounded-md text-xs font-semibold ${
                  isAuto ? 'bg-cyan-500 text-white shadow' : 'text-slate-400 hover:text-white'
                }`}
              >
                AUTO (EEG)
              </button>
              <button
                onClick={() => handleModeChange('MANUAL')}
                className={`px-3 py-1.5 rounded-md text-xs font-semibold ${
                  !isAuto ? 'bg-amber-500 text-slate-950 shadow' : 'text-slate-400 hover:text-white'
                }`}
              >
                MANUAL
              </button>
            </div>
          </div>

          {!isAuto && (
            <div className="bg-[#0F172A] border border-amber-500/30 rounded-xl p-4 flex items-center justify-between gap-3">
              <span className="text-xs font-semibold text-amber-300">Manual Relay Test:</span>
              <div className="flex gap-2">
                <button
                  onClick={() => handleManualCommand('ON')}
                  className="px-4 py-1.5 bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold rounded-lg text-xs"
                >
                  Force ON
                </button>
                <button
                  onClick={() => handleManualCommand('OFF')}
                  className="px-4 py-1.5 bg-slate-800 hover:bg-slate-700 text-white font-bold rounded-lg text-xs"
                >
                  Force OFF
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Right: State Transition Mechanics & Event History */}
        <div className="space-y-4">
          <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
                <Zap className="text-cyan-400" size={16} />
                NOT-Gate Edge-Triggered Toggle State
              </h3>
              <button
                onClick={handleReset}
                className="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded text-[10px] font-semibold flex items-center gap-1"
              >
                <RotateCcw size={12} /> Reset
              </button>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs font-mono">
              <div className="p-3 bg-slate-900 rounded-lg">
                <span className="text-slate-500 block text-[10px]">CURRENT MENTAL STATE:</span>
                <span className={`text-base font-bold ${isAlert ? 'text-cyan-400' : 'text-purple-400'}`}>
                  {status?.threshold.current_state || 'RELAXED'}
                </span>
              </div>
              <div className="p-3 bg-slate-900 rounded-lg">
                <span className="text-slate-500 block text-[10px]">PREVIOUS STATE:</span>
                <span className="text-base font-bold text-slate-300">{status?.bulb.previous_state || 'RELAXED'}</span>
              </div>
            </div>

            <div className="p-3 bg-slate-900/80 border border-slate-800 rounded-lg text-[11px] text-slate-400 space-y-1">
              <div className="flex justify-between">
                <span>Total Edge Toggles:</span>
                <strong className="text-white">{status?.bulb.alert_event_count ?? 0}</strong>
              </div>
              <div className="flex justify-between">
                <span>Bulb ON Events:</span>
                <strong className="text-amber-400">{status?.bulb.on_count ?? 0}</strong>
              </div>
              <div className="flex justify-between">
                <span>Bulb OFF Events:</span>
                <strong className="text-slate-300">{status?.bulb.off_count ?? 0}</strong>
              </div>
            </div>
          </div>

          <EventLog events={status?.bulb.event_history || []} maxItems={12} />
        </div>
      </div>
    </div>
  );
};
