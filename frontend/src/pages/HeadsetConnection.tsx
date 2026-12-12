import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { scanHeadsets, connectHeadset, disconnectHeadset } from '../services/api';
import { Bluetooth, RefreshCw, Radio, HardDrive, CheckCircle2, AlertTriangle } from 'lucide-react';

export const HeadsetConnection: React.FC = () => {
  const { status, refreshStatus } = useApp();
  const [scanning, setScanning] = useState(false);
  const [devices, setDevices] = useState<any[]>([]);
  const [mode, setMode] = useState<string>('demo');
  const [selectedDevice, setSelectedDevice] = useState<string>('DEMO');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [isError, setIsError] = useState<boolean>(false);
  const [conflictWarning, setConflictWarning] = useState<string | null>(null);

  const handleScan = async () => {
    setScanning(true);
    setMessage(null);
    setIsError(false);
    try {
      const res = await scanHeadsets();
      const found = res.data.devices || [];
      setDevices(found);
      setConflictWarning(res.data.conflict_warning || null);

      const firstGelo = found.find((d: any) => d.is_gelo) || found[0];
      if (firstGelo) {
        setSelectedDevice(firstGelo.address);
      } else {
        setMessage('No Bluetooth devices detected. Ensure headset is turned ON and Bluetooth is enabled.');
      }
    } catch (e: any) {
      setIsError(true);
      setMessage(`Scan error: ${e.message}`);
    } finally {
      setScanning(false);
    }
  };

  const handleConnect = async () => {
    setLoading(true);
    setMessage(null);
    setIsError(false);
    try {
      const addr = mode === 'demo' ? 'DEMO' : selectedDevice;
      await connectHeadset(mode, addr);
      await refreshStatus();
      setMessage(`Connected successfully in ${mode.toUpperCase()} mode!`);
    } catch (e: any) {
      setIsError(true);
      setMessage(`Connection failed: ${e.response?.data?.detail || e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleDisconnect = async () => {
    setLoading(true);
    setIsError(false);
    try {
      await disconnectHeadset();
      await refreshStatus();
      setMessage('Headset disconnected.');
    } catch (e: any) {
      setIsError(true);
      setMessage(`Disconnect failed: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const isConnected = status?.headset.connected ?? false;

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h2 className="text-xl font-bold text-white tracking-wide flex items-center gap-2">
          <Bluetooth className="text-cyan-400" />
          <span>GELO BCI HEADSET CONNECTION</span>
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Pair with Gelo / Neiry dry-electrode headset (Headphone, Headband, BrainBit) via pyneurosdk2 BLE, USB dongle, or synthetic demo mode.
        </p>
      </div>

      {conflictWarning && (
        <div className="p-4 bg-amber-500/10 border border-amber-500/40 rounded-xl flex gap-3 text-xs text-amber-200">
          <AlertTriangle className="text-amber-400 shrink-0 mt-0.5" size={18} />
          <div>
            <strong className="text-amber-300 block mb-1">Windows Bluetooth Adapter Conflict Detected</strong>
            {conflictWarning}
          </div>
        </div>
      )}

      {message && (
        <div className={`p-3 rounded-lg text-xs font-mono border ${
          isError
            ? 'bg-rose-500/10 border-rose-500/40 text-rose-300'
            : 'bg-slate-900 border-slate-700 text-cyan-300'
        }`}>
          {message}
        </div>
      )}

      {/* Mode Selection Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {[
          {
            id: 'demo',
            title: 'DEMO / SYNTHETIC',
            desc: 'Real-time 256Hz synthetic EEG with alpha/beta dynamics. Perfect for UI & hardware testing without physical headset.',
            icon: <Radio className="text-cyan-400" size={24} />,
          },
          {
            id: 'ble',
            title: 'BLUETOOTH BLE',
            desc: 'Direct pyneurosdk2 Bluetooth Low Energy pairing with physical Gelo / Headphone / Headband headset.',
            icon: <Bluetooth className="text-purple-400" size={24} />,
          },
          {
            id: 'csv',
            title: 'OFFLINE CSV REPLAY',
            desc: 'Stream previously recorded scientific EEG dataset from CSV file at 256 Hz real-time rate.',
            icon: <HardDrive className="text-emerald-400" size={24} />,
          },
        ].map((m) => (
          <div
            key={m.id}
            onClick={() => setMode(m.id)}
            className={`p-4 rounded-xl border cursor-pointer transition-all ${
              mode === m.id
                ? 'bg-cyan-500/10 border-cyan-400 shadow-glow-cyan'
                : 'bg-[#0F172A] border-slate-800 hover:border-slate-700'
            }`}
          >
            <div className="flex items-center gap-3 mb-2">
              {m.icon}
              <h3 className="text-sm font-bold text-white">{m.title}</h3>
            </div>
            <p className="text-[11px] text-slate-400 leading-relaxed">{m.desc}</p>
          </div>
        ))}
      </div>

      {/* Active Device Panel */}
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
            Connection Parameters ({mode.toUpperCase()})
          </span>
          {isConnected && (
            <span className="text-xs font-bold text-emerald-400 flex items-center gap-1.5">
              <CheckCircle2 size={16} /> Device Active: {status?.headset.device_name}
            </span>
          )}
        </div>

        {mode === 'ble' && (
          <div className="space-y-3">
            <div className="flex items-center gap-3">
              <button
                onClick={handleScan}
                disabled={scanning}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-white rounded-lg text-xs font-semibold flex items-center gap-2"
              >
                <RefreshCw size={14} className={scanning ? 'animate-spin' : ''} />
                {scanning ? 'Scanning for Headsets...' : 'Scan BLE Devices'}
              </button>
            </div>

            <div className="border border-slate-800 rounded-lg overflow-hidden divide-y divide-slate-800">
              {devices.length === 0 ? (
                <div className="p-4 text-center text-xs text-slate-500">
                  Click 'Scan BLE Devices' to discover nearby Gelo / Headphone / Headband devices.
                </div>
              ) : (
                devices.map((d, i) => (
                  <div
                    key={i}
                    onClick={() => setSelectedDevice(d.address)}
                    className={`p-3 flex items-center justify-between text-xs cursor-pointer ${
                      selectedDevice === d.address ? 'bg-cyan-500/20 text-cyan-300' : 'hover:bg-slate-800/50'
                    }`}
                  >
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-bold text-white">{d.name}</span>
                      {d.is_gelo && (
                        <span className="px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300 text-[10px] font-semibold">
                          {d.family || 'GELO BCI'}
                        </span>
                      )}
                      <span className="text-slate-500 font-mono">{d.address}</span>
                    </div>
                    <span className="font-mono text-slate-400">{d.rssi} dBm</span>
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        {/* Action Controls */}
        <div className="flex items-center gap-4 pt-2 border-t border-slate-800">
          {!isConnected ? (
            <button
              onClick={handleConnect}
              disabled={loading || (mode === 'ble' && selectedDevice === 'DEMO')}
              className="px-6 py-2.5 bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 disabled:opacity-50 text-white font-semibold rounded-lg text-xs tracking-wider uppercase shadow-lg shadow-cyan-500/20 transition"
            >
              {loading ? 'Connecting...' : `Connect in ${mode.toUpperCase()} Mode`}
            </button>
          ) : (
            <button
              onClick={handleDisconnect}
              disabled={loading}
              className="px-6 py-2.5 bg-rose-600 hover:bg-rose-500 text-white font-semibold rounded-lg text-xs tracking-wider uppercase transition"
            >
              {loading ? 'Disconnecting...' : 'Disconnect Headset'}
            </button>
          )}
        </div>
      </div>


      {/* Integration & Pairing Guide Card */}
      <div className="p-4 bg-slate-900/60 border border-cyan-500/30 rounded-xl flex gap-3 text-xs text-slate-300">
        <Bluetooth className="text-cyan-400 shrink-0 mt-0.5" size={18} />
        <div className="space-y-1">
          <strong className="text-cyan-300 block">Gelo / Neiry Headphone (LEHeadPhones2) Setup Checklist:</strong>
          <p>1. Disable your PC&apos;s built-in Bluetooth (e.g. MediaTek) in Device Manager if you have the ASUS USB-BT500 dongle plugged in — Windows disables the dongle when two Bluetooth adapters conflict.</p>
          <p>2. Pair <code className="text-cyan-300 font-mono">Headphone</code> (or <code className="text-cyan-300 font-mono">Headband</code>) in Windows Bluetooth settings (remove old stale entries first if connection fails with &quot;Unreachable&quot;).</p>
          <p>3. Ensure CapsuleImgui.exe is closed so it doesn&apos;t hold the BLE lock, then click <strong>Scan BLE Devices</strong> and <strong>Connect</strong>.</p>
        </div>
      </div>
    </div>
  );
};
