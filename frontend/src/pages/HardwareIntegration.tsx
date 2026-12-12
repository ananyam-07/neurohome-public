import React, { useState, useEffect } from 'react';
import { useApp } from '../context/AppContext';
import { getHardwarePorts, connectHardware, disconnectHardware, testHardware, sendBulbCommand } from '../services/api';
import { Radio, RefreshCw, Terminal, CheckCircle2 } from 'lucide-react';

export const HardwareIntegration: React.FC = () => {
  const { status, refreshStatus } = useApp();
  const [platform, setPlatform] = useState('ESP32');
  const [port, setPort] = useState('');
  const [baud, setBaud] = useState(9600);
  const [ports, setPorts] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [isError, setIsError] = useState(false);

  const hw = status?.hardware;
  const isConnected = hw?.connected ?? false;

  const loadPorts = async () => {
    try {
      const res = await getHardwarePorts();
      const list = res.data.ports || [];
      setPorts(list);
      // Only a USB port can be the controller; never auto-pick a Bluetooth COM port
      const current = list.find((p: any) => p.port === port && p.is_usb);
      const best = current || list.find((p: any) => p.is_usb);
      setPort(best?.port ?? '');
      if (best?.board) setPlatform(best.board);

      if (!best) {
        setIsError(false);
        if (res.data.public_demo) {
          setMessage('No COM port found. This is the online demo: its server cannot see the USB sockets on your computer. Start the app on your own PC (start_neurohome.bat), then open http://localhost:8000.');
        } else if (res.data.serial_available === false) {
          setMessage('COM ports cannot be listed because pyserial is not installed. Run: pip install pyserial, then restart the app.');
        } else {
          setMessage('No USB COM port found. Plug the controller board in with a USB data cable. Install its USB driver (CH340 or CP210x) if it still does not appear, then press Rescan.');
        }
      }
    } catch (e: any) {
      setIsError(true);
      setMessage(`Failed to enumerate ports: ${e.message}`);
    }
  };

  useEffect(() => {
    loadPorts();
  }, []);

  const handleConnect = async () => {
    setLoading(true);
    setMessage(null);
    setIsError(false);
    try {
      await connectHardware(platform, port, baud);
      await refreshStatus();
      setMessage(`Connected to ${platform} on ${port} @ ${baud} baud.`);
    } catch (e: any) {
      setIsError(true);
      setMessage(`Connection failed: ${e.response?.data?.detail || e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleDisconnect = async () => {
    setMessage(null);
    setIsError(false);
    try {
      await disconnectHardware();
      await refreshStatus();
      setMessage('Hardware controller disconnected.');
    } catch (e: any) {
      setIsError(true);
      setMessage(`Disconnect failed: ${e.message}`);
    }
  };

  const handleTestComm = async () => {
    setMessage(null);
    setIsError(false);
    try {
      const res = await testHardware();
      await refreshStatus();
      setMessage(`Test communication OK: ${res.data.response}`);
    } catch (e: any) {
      setIsError(true);
      setMessage(`Communication test failed: ${e.response?.data?.detail || e.message}`);
    }
  };

  const handleTestBulb = async (state: 'ON' | 'OFF') => {
    setMessage(null);
    setIsError(false);
    try {
      await sendBulbCommand(state);
      await refreshStatus();
      setMessage(`Board confirmed: relay ${state}.`);
    } catch (e: any) {
      setIsError(true);
      setMessage(`Failed to send BULB_${state}: ${e.response?.data?.detail || e.message}`);
    }
  };

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h2 className="text-xl font-bold text-white tracking-wide flex items-center gap-2">
          <Radio className="text-cyan-400" />
          <span>HARDWARE CONTROLLER INTEGRATION</span>
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Interface with Arduino Uno, ESP32, or Raspberry Pi microcontrollers via USB serial port to control physical relays.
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

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Left: Setup & Port Selection */}
        <div className="md:col-span-2 bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
              Serial Communication Configuration
            </h3>
            {isConnected && (
              <span className="text-xs font-bold text-emerald-400 flex items-center gap-1">
                <CheckCircle2 size={14} /> {hw?.platform} ({hw?.port})
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="text-[11px] font-semibold text-slate-400 uppercase block mb-1">
                Controller Platform
              </label>
              <select
                value={platform}
                onChange={(e) => setPlatform(e.target.value)}
                disabled={isConnected}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white"
              >
                <option value="Arduino">Arduino Uno (USB)</option>
                <option value="ESP32">ESP32 (USB / UART)</option>
                <option value="RaspberryPi">Raspberry Pi (GPIO)</option>
              </select>
            </div>

            <div>
              <label className="text-[11px] font-semibold text-slate-400 uppercase block mb-1">
                Port / Device
              </label>
              <div className="flex gap-1.5">
                <select
                  value={port}
                  onChange={(e) => setPort(e.target.value)}
                  disabled={isConnected}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white"
                >
                  {ports.map((p, i) => (
                    <option key={i} value={p.port}>
                      {p.port} {p.description ? `(${p.description})` : ''}
                    </option>
                  ))}
                  {!port && <option value="">No USB board found</option>}
                </select>
                <button
                  onClick={loadPorts}
                  disabled={isConnected}
                  className="p-2 bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-slate-300 rounded-lg"
                  title="Rescan COM Ports"
                >
                  <RefreshCw size={14} />
                </button>
              </div>
            </div>

            <div>
              <label className="text-[11px] font-semibold text-slate-400 uppercase block mb-1">
                Baud Rate
              </label>
              <select
                value={baud}
                onChange={(e) => setBaud(Number(e.target.value))}
                disabled={isConnected}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white"
              >
                <option value={9600}>9600 baud</option>
                <option value={115200}>115200 baud</option>
              </select>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3 pt-2">
            {!isConnected ? (
              <button
                onClick={handleConnect}
                disabled={loading || !port}
                className="px-6 py-2.5 bg-gradient-to-r from-emerald-600 to-cyan-600 hover:from-emerald-500 hover:to-cyan-500 text-white font-semibold rounded-lg text-xs tracking-wider uppercase"
              >
                {loading ? 'Connecting...' : 'Connect to Hardware Controller'}
              </button>
            ) : (
              <>
                <button
                  onClick={handleDisconnect}
                  className="px-6 py-2.5 bg-rose-600 hover:bg-rose-500 text-white font-semibold rounded-lg text-xs tracking-wider uppercase"
                >
                  Disconnect
                </button>
                <button
                  onClick={handleTestComm}
                  className="px-4 py-2.5 bg-slate-800 hover:bg-slate-700 text-cyan-300 font-semibold rounded-lg text-xs tracking-wider uppercase"
                >
                  Test Communication (STATUS)
                </button>
              </>
            )}
          </div>

          {/* Test Controls */}
          {isConnected && (
            <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-2">
              <span className="text-xs font-semibold text-slate-300 block">Direct Hardware Relay Test:</span>
              <div className="flex gap-3">
                <button
                  onClick={() => handleTestBulb('ON')}
                  className="px-4 py-2 bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold rounded-lg text-xs"
                >
                  Force Relay ON
                </button>
                <button
                  onClick={() => handleTestBulb('OFF')}
                  className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-white font-bold rounded-lg text-xs"
                >
                  Force Relay OFF
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Right: Wiring Info */}
        <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-3 text-xs">
          <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
            Pinout &amp; Relay Connections
          </h3>
          <div className="space-y-2 text-slate-400 font-mono text-[11px]">
            <p><strong>Arduino Uno:</strong> Pin 7 → Relay IN</p>
            <p><strong>ESP32:</strong> GPIO 16 → Relay IN</p>
            <p><strong>Raspberry Pi:</strong> GPIO 17 (Pin 11) → Relay IN</p>
            <p><strong>Power:</strong> 5V to relay VCC, GND to GND</p>
          </div>
          <div className="p-2.5 bg-amber-500/10 border border-amber-500/30 rounded text-[11px] text-amber-300">
            For college testing, connect a 5V/12V LED light. Avoid direct mains wiring unless supervised.
          </div>
        </div>
      </div>

      {/* Terminal Serial Monitor */}
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-4 space-y-2">
        <div className="flex items-center justify-between text-xs font-semibold text-slate-400 uppercase tracking-wider border-b border-slate-800 pb-2">
          <span className="flex items-center gap-2">
            <Terminal size={14} className="text-cyan-400" /> Serial Monitor ({hw?.platform || platform} @ {hw?.port || port})
          </span>
          <span className="text-[10px] text-emerald-400 font-mono">{hw?.baud || baud}-8-N-1</span>
        </div>
        <div className="h-44 overflow-y-auto bg-slate-950 p-3 rounded font-mono text-[11px] text-slate-300 space-y-1">
          {hw?.logs && hw.logs.length > 0 ? (
            hw.logs.map((log: string, idx: number) => (
              <div key={idx} className="leading-tight">
                {log}
              </div>
            ))
          ) : (
            <span className="text-slate-600">No serial traffic received yet.</span>
          )}
        </div>
      </div>
    </div>
  );
};
