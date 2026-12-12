import React from 'react';
import { motion } from 'framer-motion';

interface BulbDisplayProps {
  isOn: boolean;
  size?: 'sm' | 'md' | 'lg';
  showControls?: boolean;
  onToggle?: () => void;
}

export const BulbDisplay: React.FC<BulbDisplayProps> = ({
  isOn,
  size = 'lg',
  showControls = false,
  onToggle,
}) => {
  const sizeClasses = {
    sm: 'w-24 h-24',
    md: 'w-44 h-44',
    lg: 'w-64 h-64',
  };

  return (
    <div className="flex flex-col items-center justify-center p-6 bg-[#0F172A] border border-slate-800 rounded-2xl shadow-xl relative overflow-hidden">
      {/* Background illumination aura */}
      <div
        className={`absolute inset-0 transition-opacity duration-700 pointer-events-none ${
          isOn ? 'bg-gradient-radial from-amber-500/20 via-transparent to-transparent opacity-100' : 'opacity-0'
        }`}
      />

      {/* SVG Light Bulb Illustration */}
      <div className={`relative ${sizeClasses[size]} flex items-center justify-center`}>
        <motion.svg
          viewBox="0 0 100 120"
          className={`w-full h-full transition-all duration-500 ${isOn ? 'bulb-glow-on text-amber-400' : 'text-slate-600'}`}
          animate={{ scale: isOn ? 1.05 : 1.0 }}
          transition={{ type: 'spring', stiffness: 260, damping: 20 }}
        >
          {/* Bulb Filament */}
          <path
            d="M40 60 L45 45 L50 60 L55 45 L60 60"
            fill="none"
            stroke={isOn ? '#FFFBEB' : '#475569'}
            strokeWidth="2.5"
            strokeLinecap="round"
          />

          {/* Glass Envelope */}
          <path
            d="M 25 40 C 25 18 75 18 75 40 C 75 56 62 68 62 80 L 38 80 C 38 68 25 56 25 40 Z"
            fill={isOn ? 'url(#bulbGradientOn)' : '#1E293B'}
            stroke={isOn ? '#F59E0B' : '#475569'}
            strokeWidth="3"
          />

          {/* Screw Base */}
          <rect x="39" y="82" width="22" height="5" rx="2" fill="#64748B" />
          <rect x="41" y="89" width="18" height="5" rx="2" fill="#475569" />
          <path d="M 44 96 C 44 100 56 100 56 96 Z" fill="#334155" />

          {/* Shading / Reflection */}
          <path
            d="M 32 30 A 18 18 0 0 1 48 20"
            fill="none"
            stroke="#FFFFFF"
            strokeWidth="3"
            strokeLinecap="round"
            opacity={isOn ? 0.8 : 0.2}
          />

          {/* Gradients */}
          <defs>
            <radialGradient id="bulbGradientOn" cx="50%" cy="40%" r="50%">
              <stop offset="0%" stopColor="#FFFBEB" stopOpacity="0.95" />
              <stop offset="60%" stopColor="#FBBF24" stopOpacity="0.8" />
              <stop offset="100%" stopColor="#D97706" stopOpacity="0.5" />
            </radialGradient>
          </defs>
        </motion.svg>
      </div>

      {/* State Indicator */}
      <div className="mt-4 text-center">
        <span className={`text-sm font-semibold tracking-wider uppercase px-4 py-1.5 rounded-full border ${
          isOn
            ? 'bg-amber-500/10 text-amber-400 border-amber-500/30'
            : 'bg-slate-800 text-slate-400 border-slate-700'
        }`}>
          BULB STATE: <strong className={isOn ? 'text-amber-300' : 'text-slate-300'}>{isOn ? 'ON' : 'OFF'}</strong>
        </span>
      </div>

      {showControls && (
        <button
          onClick={onToggle}
          className={`mt-4 px-6 py-2 rounded-lg font-semibold text-xs tracking-wide uppercase transition-all shadow-md ${
            isOn
              ? 'bg-rose-600 hover:bg-rose-500 text-white'
              : 'bg-emerald-600 hover:bg-emerald-500 text-white'
          }`}
        >
          {isOn ? 'Turn Bulb OFF' : 'Turn Bulb ON'}
        </button>
      )}
    </div>
  );
};
