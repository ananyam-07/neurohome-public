export interface SystemStatus {
  headset: {
    mode: string;
    connected: boolean;
    streaming: boolean;
    device_name: string;
    device_address: string;
    dongle_detected: boolean;
    sample_rate: number;
    battery?: number | null;
    last_error?: string | null;
    demo_profile?: 'auto_cycle' | 'relaxed' | 'alert';
  };
  acquisition: {
    is_acquiring: boolean;
    signal_quality: number;
    last_value: number;
    problem?: string | null;
  };
  bulb: {
    bulb_state: 'ON' | 'OFF';
    mode: 'AUTO' | 'MANUAL';
    alert_event_count: number;
    on_count: number;
    off_count: number;
    previous_state: string;
    event_history: BulbEvent[];
  };
  hardware: {
    platform: string;
    port: string | null;
    baud: number;
    connected: boolean;
    last_error?: string | null;
    logs: string[];
  };
  threshold: {
    threshold: number;
    hysteresis: number;
    confirm_windows: number;
    current_state: 'ALERT' | 'RELAXED';
  };
  ml: {
    current_model: string;
    is_loaded: boolean;
    last_prediction?: 'ALERT' | 'RELAXED';
    last_confidence?: number;
  };
  recording: {
    is_recording: boolean;
    session: any;
  };
  calibration: {
    is_calibrating: boolean;
    step: string;
    step_duration?: number;
    elapsed_s?: number;
    progress_pct?: number;
    samples_so_far?: number;
    last_error?: string | null;
    results: any;
  };
}

export interface EEGFeatures {
  mean_amplitude: number;
  variance: number;
  std_dev: number;
  rms: number;
  peak_to_peak: number;
  delta_power: number;
  theta_power: number;
  alpha_power: number;
  beta_power: number;
  total_power: number;
  relative_alpha: number;
  relative_beta: number;
  relative_theta: number;
  relative_delta: number;
  alpha_beta_ratio: number;
  iapf: number;
  alertness_score: number;
}

export interface BulbEvent {
  event_num: number;
  timestamp: string;
  action: string;
  bulb_state: 'ON' | 'OFF';
  trigger?: string;
}

export interface SystemLog {
  timestamp: string;
  level: 'INFO' | 'WARNING' | 'ERROR' | 'DEBUG';
  message: string;
}
