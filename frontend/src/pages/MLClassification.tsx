import React, { useState, useEffect } from 'react';
import { useApp } from '../context/AppContext';
import { trainModels, listModels, selectModel, getDatasets } from '../services/api';
import { ConfusionMatrix } from '../components/ConfusionMatrix';
import { Cpu, CheckCircle2, Award, Zap, Layers } from 'lucide-react';

export const MLClassification: React.FC = () => {
  const { status, refreshStatus } = useApp();
  const [datasets, setDatasets] = useState<any[]>([]);
  const [selectedDataset, setSelectedDataset] = useState<string>('');
  const [training, setTraining] = useState<boolean>(false);
  const [results, setResults] = useState<any | null>(null);
  const [availableModels, setAvailableModels] = useState<any[]>([]);
  const [message, setMessage] = useState<string | null>(null);
  const [isError, setIsError] = useState<boolean>(false);

  const loadData = async () => {
    try {
      const [dsRes, mRes] = await Promise.all([getDatasets(), listModels()]);
      const proc = dsRes.data.processed || [];
      setDatasets(proc);
      if (proc.length > 0 && !selectedDataset) {
        setSelectedDataset(proc[0].name);
      }
      setAvailableModels(mRes.data.models || []);
    } catch (e: any) {
      setIsError(true);
      setMessage(`Failed to load ML data: ${e.message}`);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleTrain = async () => {
    if (!selectedDataset) {
      setIsError(true);
      setMessage('Please select or record a processed dataset first.');
      return;
    }
    setTraining(true);
    setMessage(null);
    setIsError(false);
    try {
      const res = await trainModels({ csv_filename: selectedDataset });
      setResults(res.data);
      await loadData();
      await refreshStatus();
      setMessage(`Training complete! Best model deployed: ${res.data.best_model}`);
    } catch (e: any) {
      setIsError(true);
      setMessage(`Training failed: ${e.response?.data?.detail || e.message}`);
    } finally {
      setTraining(false);
    }
  };

  const handleSelectModel = async (name: string) => {
    setMessage(null);
    setIsError(false);
    try {
      await selectModel(name);
      await refreshStatus();
      await loadData();
      setMessage(`Active classifier switched to: ${name}`);
    } catch (e: any) {
      setIsError(true);
      setMessage(`Failed to load model ${name}: ${e.response?.data?.detail || e.message}`);
    }
  };

  const activeModelMeta = availableModels.find((m) => m.algorithm === status?.ml.current_model);
  const featureImportance = activeModelMeta?.metrics?.feature_importance || {};
  const fiEntries = Object.entries(featureImportance)
    .sort(([, a]: any, [, b]: any) => b - a)
    .slice(0, 8);

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h2 className="text-xl font-bold text-white tracking-wide flex items-center gap-2">
          <Cpu className="text-cyan-400" />
          <span>MACHINE LEARNING CLASSIFICATION &amp; EVALUATION</span>
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Train and benchmark Random Forest, Support Vector Machine, Logistic Regression, and Decision Tree on processed EEG feature recordings.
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

      {/* Live Prediction Status */}
      <div className="p-4 bg-[#0F172A] border border-slate-800 rounded-xl flex flex-wrap items-center justify-between gap-4 text-xs">
        <div className="flex items-center gap-2.5">
          <Zap className="text-cyan-400" size={18} />
          <div>
            <span className="text-slate-400 block text-[10px] uppercase">Active Model</span>
            <strong className="text-white font-mono text-sm">{status?.ml.current_model || 'Heuristic-Rule-Based'}</strong>
          </div>
        </div>
        <div className="flex items-center gap-6 font-mono">
          <div>
            <span className="text-slate-400 block text-[10px] uppercase">Live ML Prediction</span>
            <strong className={status?.ml.last_prediction === 'ALERT' ? 'text-cyan-400 text-sm' : 'text-purple-400 text-sm'}>
              {status?.ml.last_prediction || status?.threshold.current_state || 'RELAXED'}
            </strong>
          </div>
          <div>
            <span className="text-slate-400 block text-[10px] uppercase">Confidence</span>
            <strong className="text-emerald-400 text-sm">
              {status?.ml.last_confidence !== undefined ? `${status.ml.last_confidence}%` : '—'}
            </strong>
          </div>
        </div>
      </div>

      {/* Model Training Controls */}
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-4">
        <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
          Train Classifiers on Labeled Dataset
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="text-[11px] font-semibold text-slate-400 uppercase block mb-1">
              Select Labeled Processed Dataset (CSV)
            </label>
            <select
              value={selectedDataset}
              onChange={(e) => setSelectedDataset(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white focus:border-cyan-500 focus:outline-none"
            >
              {datasets.length === 0 ? (
                <option value="">No datasets found (record in Data Recording page)</option>
              ) : (
                datasets.map((d, i) => (
                  <option key={i} value={d.name}>
                    {d.name} ({Math.max(1, Math.round(d.size / 1024))} KB)
                  </option>
                ))
              )}
            </select>
          </div>

          <div className="flex items-end">
            <button
              onClick={handleTrain}
              disabled={training || !selectedDataset}
              className="px-6 py-2.5 bg-gradient-to-r from-cyan-600 to-purple-600 hover:from-cyan-500 hover:to-purple-500 disabled:opacity-50 text-white font-semibold rounded-lg text-xs tracking-wider uppercase shadow-lg shadow-cyan-500/20 w-full"
            >
              {training ? 'Training 4 Models...' : 'Train & Benchmark All Models'}
            </button>
          </div>
        </div>
      </div>

      {/* Saved / Trained Models Library */}
      {availableModels.length > 0 && (
        <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
            <Layers size={15} className="text-purple-400" />
            Saved Trained Models
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead className="bg-slate-900/80 text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="p-2.5">Algorithm</th>
                  <th className="p-2.5">Accuracy</th>
                  <th className="p-2.5">Precision</th>
                  <th className="p-2.5">Recall</th>
                  <th className="p-2.5">F1-Score</th>
                  <th className="p-2.5 text-right">Status / Deploy</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 text-slate-300">
                {availableModels.map((m, idx) => {
                  const isActive = m.algorithm === status?.ml.current_model;
                  return (
                    <tr key={idx} className={isActive ? 'bg-cyan-500/10' : ''}>
                      <td className="p-2.5 font-bold text-white">{m.algorithm}</td>
                      <td className="p-2.5">{((m.metrics?.accuracy || 0) * 100).toFixed(1)}%</td>
                      <td className="p-2.5">{((m.metrics?.precision || 0) * 100).toFixed(1)}%</td>
                      <td className="p-2.5">{((m.metrics?.recall || 0) * 100).toFixed(1)}%</td>
                      <td className="p-2.5 font-bold text-cyan-300">{((m.metrics?.f1_score || 0) * 100).toFixed(1)}%</td>
                      <td className="p-2.5 text-right">
                        {isActive ? (
                          <span className="px-2.5 py-1 rounded bg-emerald-500/20 text-emerald-300 text-[10px] font-bold">
                            ACTIVE
                          </span>
                        ) : (
                          <button
                            onClick={() => handleSelectModel(m.algorithm)}
                            className="px-3 py-1 bg-slate-800 hover:bg-slate-700 text-xs rounded text-slate-200"
                          >
                            Select
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Feature Importance for Active Model */}
      {fiEntries.length > 0 && (
        <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
            Feature Importance ({status?.ml.current_model})
          </h3>
          <div className="space-y-2">
            {fiEntries.map(([feat, val]: any) => {
              const pct = Math.min(100, Math.round(val * 100));
              return (
                <div key={feat} className="flex items-center gap-3 text-xs font-mono">
                  <span className="w-36 text-slate-400 truncate">{feat}</span>
                  <div className="flex-1 h-2 bg-slate-900 rounded-full overflow-hidden">
                    <div className="h-full bg-purple-500 rounded-full" style={{ width: `${pct}%` }} />
                  </div>
                  <span className="w-12 text-right text-purple-300">{(val * 100).toFixed(1)}%</span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Latest Benchmark Confusion Matrix */}
      {results?.best_model && results.comparison?.[results.best_model] && (
        <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
              <Award className="text-amber-400" size={16} />
              Latest Training Confusion Matrix ({results.best_model})
            </h3>
            <span className="text-[10px] text-slate-400 font-mono">
              Samples: {results.sample_count} | Test Split: 25%
            </span>
          </div>
          <ConfusionMatrix
            matrix={results.comparison[results.best_model].confusion_matrix}
            labels={results.comparison[results.best_model].labels}
          />
        </div>
      )}
    </div>
  );
};
