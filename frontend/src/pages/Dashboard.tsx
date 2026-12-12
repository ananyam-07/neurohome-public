import React from 'react';
import { useApp } from '../context/AppContext';
import { MetricCard } from '../components/MetricCard';
import { StatusBadge } from '../components/StatusBadge';
import { BulbDisplay } from '../components/BulbDisplay';
import { AlertnessGauge } from '../components/AlertnessGauge';
import { EEGChart } from '../components/EEGChart';
import { EventLog } from '../components/EventLog';
import {
  Activity,
  Bluetooth,
  Cpu,
  Radio,
  Zap,
  TrendingUp,
  ShieldCheck,
  Power,
  RotateCw,
} from 'lucide-react';
import { sendBulbCommand } from '../services/api';

export const Dashboard: React.FC = () => {
  const { status, features, eegData, refreshStatus } = useApp();

  const headsetConnected = status?.headset.connected ?? false;
  const isAlert = status?.threshold.current_state === 'ALERT';
  const alertnessScore = features?.alertness_score ?? 50;
  const thresholdVal = status?.threshold.threshold ?? 65;
  const bulbOn = status?.bulb.bulb_state === 'ON';

  const handleBulbToggle = async () => {
    try {
      await sendBulbCommand('TOGGLE');
      await refreshStatus();
    } catch (e: any) {
      window.alert(e.response?.data?.detail || `Failed to toggle bulb: ${e.message}`);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Welcome / Header Banner */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between pb-4 border-b border-slate-800 gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-white flex items-center gap-3">
            <span>NEUROHOME SYSTEM DASHBOARD</span>
            <StatusBadge
              label={headsetConnected ? 'LIVE STREAM' : 'HEADSET STANDBY'}
              status={headsetConnected ? 'online' : 'warning'}
            />
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Real-time Gelo BCI acquisition, ML mental state classification & edge-triggered appliance automation.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <StatusBadge
            label={status?.hardware.connected ? 'HARDWARE CONNECTED' : 'HARDWARE OFFLINE'}
            status={status?.hardware.connected ? 'online' : 'offline'}
            subtext={status?.hardware.platform}
          />
          <button
            onClick={refreshStatus}
            className="p-2 rounded-lg bg-slate-800 text-slate-300 hover:text-white hover:bg-slate-700 transition"
            title="Refresh System Status"
          >
            <RotateCw size={16} />
          </button>
        </div>
      </div>


      {status?.acquisition.problem && (
        <div className="p-3 rounded-lg text-xs border bg-rose-500/10 border-rose-500/40 text-rose-300">
          {status.acquisition.problem} The bulb will not switch until the signal is good.
        </div>
      )}

      {/* 14 Status Metric Cards in Grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-3">
        <MetricCard
          title="Headset"
          value={headsetConnected ? 'ONLINE' : 'OFFLINE'}
          icon={<Bluetooth size={16} />}
          color={headsetConnected ? 'green' : 'amber'}
          subtext={status?.headset.device_name}
        />
        <MetricCard
          title="Acquisition"
          value={status?.acquisition.is_acquiring ? 'RUNNING' : 'STOPPED'}
          icon={<Activity size={16} />}
          color={status?.acquisition.is_acquiring ? 'cyan' : 'blue'}
          subtext={`${status?.headset.sample_rate ?? 256} Hz`}
        />
        <MetricCard
          title="Mental State"
          value={status?.threshold.current_state || 'RELAXED'}
          icon={<Zap size={16} />}
          color={isAlert ? 'cyan' : 'purple'}
          subtext="Confirmed Window"
        />
        <MetricCard
          title="Alertness"
          value={Math.round(alertnessScore)}
          unit="%"
          icon={<TrendingUp size={16} />}
          color="cyan"
          subtext={`Threshold: ${thresholdVal}%`}
        />
        <MetricCard
          title="ML Classifier"
          value={status?.ml.is_loaded ? 'ACTIVE' : 'HEURISTIC'}
          icon={<Cpu size={16} />}
          color="purple"
          subtext={status?.ml.current_model || 'Standard'}
        />
        <MetricCard
          title="Controller"
          value={bulbOn ? 'ON' : 'OFF'}
          icon={<Power size={16} />}
          color={bulbOn ? 'amber' : 'blue'}
          subtext={`Mode: ${status?.bulb.mode || 'AUTO'}`}
        />
        <MetricCard
          title="Alert Events"
          value={status?.bulb.alert_event_count ?? 0}
          icon={<ShieldCheck size={16} />}
          color="green"
          subtext="NOT-Gate Toggles"
        />
      </div>

      {/* Main Interactive Visual Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Animated Bulb & Appliance Control */}
        <div className="flex flex-col gap-4">
          <BulbDisplay
            isOn={bulbOn}
            size="md"
            showControls={status?.bulb.mode === 'MANUAL'}
            onToggle={handleBulbToggle}
          />

          <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-4 text-xs font-mono space-y-2 text-slate-300">
            <div className="flex justify-between border-b border-slate-800/80 pb-1.5">
              <span className="text-slate-400">NOT-Gate Rule:</span>
              <span className="text-cyan-400">RELAXED → ALERT Edge Only</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Total ON Events:</span>
              <span className="text-amber-400 font-bold">{status?.bulb.on_count ?? 0}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Total OFF Events:</span>
              <span className="text-slate-300 font-bold">{status?.bulb.off_count ?? 0}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Signal Quality:</span>
              <span className="text-emerald-400 font-bold">{status?.acquisition.signal_quality ?? 95}%</span>
            </div>
          </div>
        </div>

        {/* Center: Alertness Gauge & EEG Waveform */}
        <div className="space-y-4">
          <AlertnessGauge
            score={alertnessScore}
            threshold={thresholdVal}
            state={status?.threshold.current_state || 'RELAXED'}
          />

          <EEGChart data={eegData} height={160} />
        </div>

        {/* Right: Edge-Triggered Appliance Event Log */}
        <div className="h-full">
          <EventLog events={status?.bulb.event_history || []} maxItems={8} />
        </div>
      </div>
    </div>
  );
};
