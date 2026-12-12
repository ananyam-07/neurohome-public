import React, { useState, useEffect } from 'react';
import { useApp } from '../context/AppContext';
import { startCalibration, stopCalibration, setManualThreshold } from '../services/api';
import { Compass, Play, Square, CheckCircle, Sliders } from 'lucide-react';

export const BaselineCalibration: React.FC = () => {
  const { status, refreshStatus } = useApp();
  const [duration, setDuration] = useState(30);
  const [manualVal, setManualVal] = useState(65);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [isError, setIsError] = useState(false);

  const cal = status?.calibration;
  const isCalibrating = cal?.is_calibrating ?? false;

  useEffect(() => {
    if (status?.threshold.threshold !== undefined) {
      setManualVal(Math.round(status.threshold.threshold));
    }
  }, [status?.threshold.threshold]);

  const handleStart = async () => {
    setLoading(true);
    setMessage(null);
    setIsError(false);
    try {
      await startCalibration(duration);
      await refreshStatus();
      setMessage(`Calibration started (${duration}s per stage). Relax calmly for Stage 1.`);
    } catch (e: any) {
      setIsError(true);
      setMessage(`Failed to start calibration: ${e.response?.data?.detail || e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleStop = async () => {
    setLoading(true);
    setMessage(null);
    setIsError(false);
    try {
      await stopCalibration();
      await refreshStatus();
      setMessage('Calibration stopped.');
    } catch (e: any) {
      setIsError(true);
      setMessage(`Failed to stop calibration: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleSetManual = async () => {
    setMessage(null);
    setIsError(false);
    try {
      await setManualThreshold(manualVal);
      await refreshStatus();
      setMessage(`Alertness threshold updated and applied: ${manualVal}%`);
    } catch (e: any) {
      setIsError(true);
      setMessage(`Failed to update threshold: ${e.response?.data?.detail || e.message}`);
    }
  };

  const progressPct = cal?.progress_pct ?? 0;
  const elapsedS = cal?.elapsed_s ?? 0;
  const stepDur = cal?.step_duration ?? duration;

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h2 className="text-xl font-bold text-white tracking-wide flex items-center gap-2">
          <Compass className="text-cyan-400" />
          <span>PERSONALIZED BASELINE CALIBRATION</span>
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Calculate individual resting alpha/beta dynamics to personalize the ALERT/RELAXED boundary threshold.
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

      {(cal?.last_error || status?.acquisition.problem) && (
        <div className="p-3 rounded-lg text-xs border bg-rose-500/10 border-rose-500/40 text-rose-300">
          {status?.acquisition.problem || cal?.last_error}
        </div>
      )}

      {/* 2-Step Calibration Wizard */}
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
            Calibration Protocol (2-Stage Task)
          </h3>

          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-400">Duration per stage:</span>
            <select
              value={duration}
              onChange={(e) => setDuration(Number(e.target.value))}
              disabled={isCalibrating}
              className="bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1 text-xs text-white"
            >
              <option value={10}>10 sec (Quick)</option>
              <option value={20}>20 sec</option>
              <option value={30}>30 sec (Standard)</option>
              <option value={60}>60 sec (Full)</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className={`p-4 rounded-xl border transition-all ${
            cal?.step === 'relaxed_baseline'
              ? 'bg-purple-500/10 border-purple-500/50 text-purple-200'
              : 'bg-slate-900 border-slate-800 text-slate-400'
          }`}>
            <span className="text-[10px] font-bold block mb-1 uppercase tracking-wider">STAGE 1</span>
            <h4 className="text-sm font-bold text-white mb-1">Eyes-Open Relaxed Rest</h4>
            <p className="text-xs">
              Sit still, breathe normally, and relax without engaging in active mental calculations.
            </p>
          </div>

          <div className={`p-4 rounded-xl border transition-all ${
            cal?.step === 'alert_baseline'
              ? 'bg-cyan-500/10 border-cyan-500/50 text-cyan-200'
              : 'bg-slate-900 border-slate-800 text-slate-400'
          }`}>
            <span className="text-[10px] font-bold block mb-1 uppercase tracking-wider">STAGE 2</span>
            <h4 className="text-sm font-bold text-white mb-1">Attention Concentration Task</h4>
            <p className="text-xs">
              Perform mental arithmetic (e.g. counting backwards by 7s) to elicit active beta rhythms.
            </p>
          </div>
        </div>

        {isCalibrating && (
          <div className="p-3 bg-cyan-500/10 border border-cyan-500/30 rounded-lg space-y-2">
            <div className="text-xs font-mono text-cyan-300 flex items-center justify-between">
              <span>
                RUNNING: {cal?.step === 'relaxed_baseline' ? 'Stage 1 (Relaxed Rest)' : 'Stage 2 (Attention Task)'}
              </span>
              <span>{elapsedS.toFixed(0)}s / {stepDur}s ({progressPct.toFixed(0)}%)</span>
            </div>
            <div className="w-full h-2 bg-slate-900 rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-purple-500 to-cyan-400 transition-all duration-300"
                style={{ width: `${progressPct}%` }}
              />
            </div>
          </div>
        )}

        <div className="flex items-center gap-3 pt-2">
          {!isCalibrating ? (
            <button
              onClick={handleStart}
              disabled={loading}
              className="px-6 py-2.5 bg-gradient-to-r from-purple-600 to-cyan-600 hover:from-purple-500 hover:to-cyan-500 text-white font-semibold rounded-lg text-xs tracking-wider uppercase flex items-center gap-2"
            >
              <Play size={14} /> Start Baseline Calibration
            </button>
          ) : (
            <button
              onClick={handleStop}
              disabled={loading}
              className="px-6 py-2.5 bg-slate-800 hover:bg-slate-700 text-white font-semibold rounded-lg text-xs tracking-wider uppercase flex items-center gap-2 border border-slate-700"
            >
              <Square size={14} /> Abort Calibration
            </button>
          )}
        </div>
      </div>

      {/* Calibration Results Card */}
      {cal?.results && (
        <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-4">
          <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
            <CheckCircle size={16} className="text-emerald-400" />
            Calibration Results & Active Threshold ({status?.threshold.threshold ?? cal.results.calculated_threshold}%)
          </h3>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs font-mono">
            <div className="p-3 bg-slate-900 rounded-lg">
              <span className="text-slate-500 block text-[10px]">RELAXED SCORE:</span>
              <strong className="text-purple-400 text-lg">{cal.results.relaxed_mean_score}%</strong>
            </div>
            <div className="p-3 bg-slate-900 rounded-lg">
              <span className="text-slate-500 block text-[10px]">ALERT SCORE:</span>
              <strong className="text-cyan-400 text-lg">{cal.results.alert_mean_score}%</strong>
            </div>
            <div className="p-3 bg-slate-900 rounded-lg">
              <span className="text-slate-500 block text-[10px]">ALPHA POWER:</span>
              <strong className="text-white text-lg">{cal.results.baseline_alpha_power} µV²</strong>
            </div>
            <div className="p-3 bg-slate-900 rounded-lg">
              <span className="text-slate-500 block text-[10px]">CALCULATED THRESHOLD:</span>
              <strong className="text-amber-400 text-lg">{cal.results.calculated_threshold}%</strong>
            </div>
          </div>
        </div>
      )}

      {/* Manual Fine-Tuning Slider */}
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-3">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
            <Sliders size={16} className="text-amber-400" />
            Manual Threshold Adjustment
          </span>
          <span className="text-amber-400 font-mono font-bold text-sm">{manualVal}%</span>
        </div>

        <input
          type="range"
          min="20"
          max="90"
          value={manualVal}
          onChange={(e) => setManualVal(Number(e.target.value))}
          className="w-full accent-cyan-400 h-2 bg-slate-800 rounded-lg cursor-pointer"
        />

        <div className="flex justify-end pt-2">
          <button
            onClick={handleSetManual}
            className="px-5 py-2 bg-slate-800 hover:bg-slate-700 text-cyan-300 font-semibold rounded-lg text-xs"
          >
            Apply Manual Threshold
          </button>
        </div>
      </div>
    </div>
  );
};
