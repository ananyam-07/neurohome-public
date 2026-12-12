import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Bluetooth,
  Activity,
  Disc,
  Compass,
  Cpu,
  Lightbulb,
  Radio,
  Database,
  Terminal,
  Settings as SettingsIcon,
} from 'lucide-react';

export const Sidebar: React.FC = () => {
  const navItems = [
    { to: '/', label: 'Dashboard', icon: <LayoutDashboard size={18} /> },
    { to: '/headset', label: 'Headset Connection', icon: <Bluetooth size={18} /> },
    { to: '/live-eeg', label: 'Live EEG Monitoring', icon: <Activity size={18} /> },
    { to: '/recording', label: 'EEG Data Recording', icon: <Disc size={18} /> },
    { to: '/calibration', label: 'Baseline Calibration', icon: <Compass size={18} /> },
    { to: '/ml-classification', label: 'ML Classification', icon: <Cpu size={18} /> },
    { to: '/appliance-control', label: 'Appliance Control', icon: <Lightbulb size={18} /> },
    { to: '/hardware', label: 'Hardware Integration', icon: <Radio size={18} /> },
    { to: '/datasets', label: 'Dataset Management', icon: <Database size={18} /> },
    { to: '/logs', label: 'System Logs', icon: <Terminal size={18} /> },
    { to: '/settings', label: 'Settings', icon: <SettingsIcon size={18} /> },
  ];

  return (
    <aside className="w-64 bg-[#080E1A] border-r border-slate-800/80 flex flex-col h-screen fixed left-0 top-0 z-40 select-none">
      {/* Brand Header */}
      <div className="p-5 border-b border-slate-800/80 flex flex-col gap-1">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-cyan-500 to-purple-600 flex items-center justify-center shadow-lg shadow-cyan-500/20">
            <span className="text-white font-extrabold text-lg">Ψ</span>
          </div>
          <div>
            <h1 className="text-base font-extrabold tracking-wider bg-clip-text text-transparent bg-gradient-to-r from-cyan-400 to-purple-400">
              NEUROHOME
            </h1>
            <span className="text-[9px] uppercase tracking-widest text-slate-500 block -mt-0.5">
              EEG Smart Appliance Control
            </span>
          </div>
        </div>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 overflow-y-auto p-3 space-y-1">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-xs font-medium transition-all ${
                isActive
                  ? 'bg-gradient-to-r from-cyan-500/15 to-purple-500/10 text-cyan-400 border-l-2 border-cyan-400 shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
              }`
            }
          >
            {item.icon}
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>

      {/* Footer Info */}
      <div className="p-4 border-t border-slate-800/80 text-[10px] text-slate-500 font-mono text-center">
        Brainwave Intelligent Home Automation
        <div className="text-[9px] text-slate-600 mt-0.5">Gelo BCI v1.0 • College Engineering</div>
      </div>
    </aside>
  );
};
