import React from 'react';
import { useApp } from '../context/AppContext';
import { EEGChart } from '../components/EEGChart';
import { PowerBandChart } from '../components/PowerBandChart';
import { AlertnessGauge } from '../components/AlertnessGauge';
import { MetricCard } from '../components/MetricCard';
import { Activity, Radio, Cpu, BarChart2 } from 'lucide-react';

export const LiveEEG: React.FC = () => {
  const { status, features, eegData } = useApp();

  const isAlert = status?.threshold.current_state === 'ALERT';

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white tracking-wide flex items-center gap-2">
          <Activity className="text-cyan-400" />
          <span>SCIENTIFIC LIVE EEG MONITORING</span>
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Sliding-window signal processing, Welch power spectral density, band rhythms, and real-time neurometric indices.
        </p>
      </div>

      {/* Full-Width Rolling EEG Oscilloscope */}
      <EEGChart data={eegData} height={260} title="LIVE PREPROCESSED EEG CHANNEL (µV) • BANDPASS 0.5 - 45 Hz + 50 Hz NOTCH" />

      {/* Quick Spectral Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <MetricCard
          title="Delta Power (0.5-4Hz)"
          value={features ? features.delta_power : '0.00'}
          unit="µV²"
          color="purple"
          subtext={`Rel: ${features ? Math.round(features.relative_delta * 100) : 0}%`}
        />
        <MetricCard
          title="Theta Power (4-8Hz)"
          value={features ? features.theta_power : '0.00'}
          unit="µV²"
          color="blue"
          subtext={`Rel: ${features ? Math.round(features.relative_theta * 100) : 0}%`}
        />
        <MetricCard
          title="Alpha Power (8-13Hz)"
          value={features ? features.alpha_power : '0.00'}
          unit="µV²"
          color="cyan"
          subtext={`Rel: ${features ? Math.round(features.relative_alpha * 100) : 0}%`}
        />
        <MetricCard
          title="Beta Power (13-30Hz)"
          value={features ? features.beta_power : '0.00'}
          unit="µV²"
          color="green"
          subtext={`Rel: ${features ? Math.round(features.relative_beta * 100) : 0}%`}
        />
      </div>

      {/* Visual Graphs & Diagnostic Indices */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <PowerBandChart features={features} height={240} />

        <div className="flex flex-col gap-4">
          <AlertnessGauge
            score={features?.alertness_score ?? 50}
            threshold={status?.threshold.threshold ?? 65}
            state={status?.threshold.current_state || 'RELAXED'}
          />

          <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-4 grid grid-cols-2 gap-3 text-xs font-mono text-slate-300">
            <div>
              <span className="text-slate-500 block text-[10px]">RMS AMPLITUDE:</span>
              <strong className="text-white text-sm">{features?.rms ?? 0} µV</strong>
            </div>
            <div>
              <span className="text-slate-500 block text-[10px]">PEAK-TO-PEAK:</span>
              <strong className="text-white text-sm">{features?.peak_to_peak ?? 0} µV</strong>
            </div>
            <div>
              <span className="text-slate-500 block text-[10px]">ALPHA/BETA RATIO:</span>
              <strong className="text-cyan-400 text-sm">{features?.alpha_beta_ratio ?? 1.0}</strong>
            </div>
            <div>
              <span className="text-slate-500 block text-[10px]">ALPHA PEAK (IAPF):</span>
              <strong className="text-purple-400 text-sm">{features?.iapf ?? 10.0} Hz</strong>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
