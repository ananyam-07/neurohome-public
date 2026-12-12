import axios from 'axios';

// Empty when the backend serves this page itself (local use); set on the hosted website
export const BACKEND_URL = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '');

const api = axios.create({
  baseURL: `${BACKEND_URL}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const getStatus = () => api.get('/status');

// Headset
export const scanHeadsets = () => api.get('/headset/scan');
export const connectHeadset = (mode: string, address: string) =>
  api.post('/headset/connect', { mode, address });
export const disconnectHeadset = () => api.post('/headset/disconnect');
export const setDemoProfile = (profile: 'auto_cycle' | 'relaxed' | 'alert') =>
  api.post('/headset/demo_profile', { profile });
export const startEEG = () => api.post('/eeg/start');
export const stopEEG = () => api.post('/eeg/stop');

// Recording
export const startRecording = (session_name: string, condition: string, participant_id: string = 'P001') =>
  api.post('/recording/start', { session_name, condition, participant_id });
export const stopRecording = () => api.post('/recording/stop');
export const listRecordings = () => api.get('/recordings');
export const deleteRecording = (session_id: string) => api.delete(`/recordings/${session_id}`);

// Calibration
export const startCalibration = (duration: number = 30) =>
  api.post(`/calibration/start?duration=${duration}`);
export const stopCalibration = () => api.post('/calibration/stop');
export const getCalibrationResults = () => api.get('/calibration/results');
export const setManualThreshold = (threshold: number) => {
  const formData = new FormData();
  formData.append('threshold', threshold.toString());
  return api.post('/calibration/manual_threshold', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
};

// ML
export const trainModels = (data: { csv_filename: string; feature_cols?: string[]; algorithms?: string[] }) =>
  api.post('/ml/train', data);
export const listModels = () => api.get('/ml/models');
export const selectModel = (model_name: string) => {
  const formData = new FormData();
  formData.append('model_name', model_name);
  return api.post('/ml/select', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
};

// Hardware & Appliance Control
export const getHardwarePorts = () => api.get('/hardware/ports');
export const connectHardware = (platform: string, port: string, baud: number) =>
  api.post('/hardware/connect', { platform, port, baud });
export const disconnectHardware = () => api.post('/hardware/disconnect');
export const testHardware = () => api.post('/hardware/test');
export const sendBulbCommand = (state: 'ON' | 'OFF' | 'TOGGLE') =>
  api.post('/hardware/bulb', { state });
export const setControlMode = (mode: 'AUTO' | 'MANUAL') => {
  const formData = new FormData();
  formData.append('mode', mode);
  return api.post('/control/mode', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
};
export const resetControlCounters = () => api.post('/control/reset');

// Settings
export const updateThresholdSettings = (data: { threshold: number; hysteresis?: number; confirm_windows?: number }) =>
  api.post('/settings/threshold', data);

// Logs & Datasets
export const getLogs = (limit: number = 200, level: string = 'ALL') =>
  api.get(`/logs?limit=${limit}&level=${level}`);
export const getDatasets = () => api.get('/datasets');
export const uploadDataset = (file: File, dataset_type: 'raw' | 'processed' = 'processed') => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('dataset_type', dataset_type);
  return api.post('/datasets/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
};
export const downloadDatasetUrl = (dataset_type: 'raw' | 'processed', filename: string) =>
  `${BACKEND_URL}/api/datasets/download/${dataset_type}/${encodeURIComponent(filename)}`;
export const deleteDataset = (dataset_type: 'raw' | 'processed', filename: string) =>
  api.delete(`/datasets/${dataset_type}/${encodeURIComponent(filename)}`);

export default api;
