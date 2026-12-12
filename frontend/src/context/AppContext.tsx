import React, { createContext, useContext, useState, useEffect } from 'react';
import { SystemStatus, EEGFeatures, BulbEvent } from '../types';
import { getStatus } from '../services/api';
import { wsClient } from '../services/websocket';

interface EEGPoint {
  time: number;
  val: number;
}

interface AppContextType {
  status: SystemStatus | null;
  features: EEGFeatures | null;
  eegData: EEGPoint[];
  wsConnected: boolean;
  backendOnline: boolean;
  latestEvent: BulbEvent | null;
  refreshStatus: () => Promise<void>;
}

const AppContext = createContext<AppContextType | undefined>(undefined);

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [features, setFeatures] = useState<EEGFeatures | null>(null);
  const [eegData, setEegData] = useState<EEGPoint[]>([]);
  const [wsConnected, setWsConnected] = useState<boolean>(false);
  const [backendOnline, setBackendOnline] = useState<boolean>(true);
  const [latestEvent, setLatestEvent] = useState<BulbEvent | null>(null);

  const refreshStatus = async () => {
    try {
      const res = await getStatus();
      setStatus(res.data);
      setBackendOnline(true);
    } catch (e) {
      setBackendOnline(false);
    }
  };

  useEffect(() => {
    refreshStatus();
    wsClient.connect();

    const unsubConn = wsClient.on('connection_status', (data) => {
      setWsConnected(data.connected);
    });

    const unsubSample = wsClient.on('eeg_sample', (data) => {
      setEegData((prev) => {
        const next = [...prev, { time: data.timestamp, val: data.amplitude }];
        return next.length > 300 ? next.slice(-300) : next;
      });
    });

    const unsubFeatures = wsClient.on('eeg_features', (data) => {
      setFeatures(data);
    });

    const unsubClass = wsClient.on('classification', (data) => {
      setStatus((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          threshold: {
            ...prev.threshold,
            current_state: data.state,
            threshold: data.threshold,
          },
          ml: {
            ...prev.ml,
            current_model: data.model,
            last_prediction: data.ml_prediction ?? prev.ml.last_prediction,
            last_confidence: data.ml_confidence ?? prev.ml.last_confidence,
          },
        };
      });
    });

    const unsubBulb = wsClient.on('bulb_event', (eventData: BulbEvent) => {
      setLatestEvent(eventData);
      setStatus((prev) => {
        if (!prev) return prev;
        const newHist = [eventData, ...prev.bulb.event_history];
        return {
          ...prev,
          bulb: {
            ...prev.bulb,
            bulb_state: eventData.bulb_state,
            alert_event_count: eventData.event_num,
            event_history: newHist.slice(0, 50),
          },
        };
      });
    });

    const interval = setInterval(refreshStatus, 1500);

    return () => {
      unsubConn();
      unsubSample();
      unsubFeatures();
      unsubClass();
      unsubBulb();
      clearInterval(interval);
    };
  }, []);

  return (
    <AppContext.Provider
      value={{
        status,
        features,
        eegData,
        wsConnected,
        backendOnline,
        latestEvent,
        refreshStatus,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) throw new Error('useApp must be used within an AppProvider');
  return context;
};
