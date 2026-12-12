import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { AppProvider, useApp } from './context/AppContext';
import { BACKEND_URL } from './services/api';
import { Sidebar } from './components/Sidebar';
import { Dashboard } from './pages/Dashboard';
import { HeadsetConnection } from './pages/HeadsetConnection';
import { LiveEEG } from './pages/LiveEEG';
import { DataRecording } from './pages/DataRecording';
import { BaselineCalibration } from './pages/BaselineCalibration';
import { MLClassification } from './pages/MLClassification';
import { ApplianceControl } from './pages/ApplianceControl';
import { HardwareIntegration } from './pages/HardwareIntegration';
import { DatasetManagement } from './pages/DatasetManagement';
import { SystemLogs } from './pages/SystemLogs';
import { Settings } from './pages/Settings';
import { AlertTriangle } from 'lucide-react';

const AppShell: React.FC = () => {
  const { backendOnline } = useApp();

  return (
    <div className="min-h-screen bg-[#0B1120] text-slate-100 flex">
      <Sidebar />

      <main className="flex-1 ml-64 p-8 min-h-screen overflow-y-auto">
        {!backendOnline && BACKEND_URL && (
          <div className="mb-6 p-4 rounded-xl bg-slate-900 border border-cyan-500/30 text-cyan-200 text-xs">
            The server is waking up. This can take about a minute; the page connects by itself.
          </div>
        )}
        {!backendOnline && !BACKEND_URL && (
          <div className="mb-6 p-4 rounded-xl bg-rose-500/10 border border-rose-500/40 text-rose-200 text-xs flex items-start gap-3">
            <AlertTriangle className="text-rose-400 shrink-0 mt-0.5" size={18} />
            <div>
              <strong className="text-rose-300 block mb-0.5">Backend API Disconnected (Port 8000)</strong>
              Cannot reach the Python FastAPI backend. Start it with{' '}
              <code className="font-mono text-cyan-300">python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000</code>{' '}
              or run <code className="font-mono text-cyan-300">start_neurohome.bat</code>.
            </div>
          </div>
        )}

        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/headset" element={<HeadsetConnection />} />
          <Route path="/live-eeg" element={<LiveEEG />} />
          <Route path="/recording" element={<DataRecording />} />
          <Route path="/calibration" element={<BaselineCalibration />} />
          <Route path="/ml-classification" element={<MLClassification />} />
          <Route path="/appliance-control" element={<ApplianceControl />} />
          <Route path="/hardware" element={<HardwareIntegration />} />
          <Route path="/datasets" element={<DatasetManagement />} />
          <Route path="/logs" element={<SystemLogs />} />
          <Route path="/settings" element={<Settings />} />
        </Routes>
      </main>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <AppProvider>
      <BrowserRouter>
        <AppShell />
      </BrowserRouter>
    </AppProvider>
  );
};

export default App;
