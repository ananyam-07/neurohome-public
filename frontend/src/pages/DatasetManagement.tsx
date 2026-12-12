import React, { useState, useEffect } from 'react';
import { getDatasets, uploadDataset, downloadDatasetUrl, deleteDataset } from '../services/api';
import { Database, Upload, FileText, HardDrive, Download, Trash2 } from 'lucide-react';

export const DatasetManagement: React.FC = () => {
  const [datasets, setDatasets] = useState<{ raw: any[]; processed: any[] }>({ raw: [], processed: [] });
  const [tab, setTab] = useState<'processed' | 'raw'>('processed');
  const [fileToUpload, setFileToUpload] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [isError, setIsError] = useState(false);

  const loadData = async () => {
    try {
      const res = await getDatasets();
      setDatasets(res.data);
    } catch (e: any) {
      setIsError(true);
      setMessage(`Failed to load datasets: ${e.message}`);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleUpload = async () => {
    if (!fileToUpload) return;
    setUploading(true);
    setMessage(null);
    setIsError(false);
    try {
      await uploadDataset(fileToUpload, tab);
      setFileToUpload(null);
      await loadData();
      setMessage('Dataset uploaded successfully!');
    } catch (e: any) {
      setIsError(true);
      setMessage(`Upload failed: ${e.response?.data?.detail || e.message}`);
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (filename: string) => {
    if (!confirm(`Delete ${filename}?`)) return;
    setMessage(null);
    setIsError(false);
    try {
      await deleteDataset(tab, filename);
      await loadData();
      setMessage(`Deleted ${filename}.`);
    } catch (e: any) {
      setIsError(true);
      setMessage(`Delete failed: ${e.response?.data?.detail || e.message}`);
    }
  };

  const currentList = tab === 'processed' ? datasets.processed : datasets.raw;

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h2 className="text-xl font-bold text-white tracking-wide flex items-center gap-2">
          <Database className="text-cyan-400" />
          <span>DATASET MANAGEMENT &amp; STORAGE</span>
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Review, upload, download, and manage continuous raw EEG recordings and extracted scientific feature datasets.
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

      {/* Tabs */}
      <div className="flex gap-2 border-b border-slate-800 pb-2">
        <button
          onClick={() => setTab('processed')}
          className={`px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-2 ${
            tab === 'processed'
              ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30'
              : 'text-slate-400 hover:text-white'
          }`}
        >
          <FileText size={14} /> Processed Feature Datasets ({datasets.processed.length})
        </button>
        <button
          onClick={() => setTab('raw')}
          className={`px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-2 ${
            tab === 'raw'
              ? 'bg-purple-500/20 text-purple-400 border border-purple-500/30'
              : 'text-slate-400 hover:text-white'
          }`}
        >
          <HardDrive size={14} /> Raw EEG Sample Recordings ({datasets.raw.length})
        </button>
      </div>

      {/* Upload Box */}
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-3">
        <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
          <Upload size={16} className="text-cyan-400" />
          Upload External CSV Dataset
        </h3>
        <div className="flex items-center gap-3">
          <input
            type="file"
            accept=".csv"
            onChange={(e) => setFileToUpload(e.target.files ? e.target.files[0] : null)}
            className="text-xs text-slate-400 file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-slate-800 file:text-slate-200 hover:file:bg-slate-700"
          />
          <button
            onClick={handleUpload}
            disabled={!fileToUpload || uploading}
            className="px-5 py-2 bg-cyan-600 hover:bg-cyan-500 text-white rounded-lg text-xs font-semibold disabled:opacity-50"
          >
            {uploading ? 'Uploading...' : 'Upload to Library'}
          </button>
        </div>
      </div>

      {/* File List */}
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl overflow-hidden">
        <table className="w-full text-left text-xs font-mono">
          <thead className="bg-slate-900/80 text-slate-400 border-b border-slate-800">
            <tr>
              <th className="p-3">File Name</th>
              <th className="p-3">File Size</th>
              <th className="p-3">Format</th>
              <th className="p-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800 text-slate-300">
            {currentList.length === 0 ? (
              <tr>
                <td colSpan={4} className="p-4 text-center text-slate-500 font-sans">
                  No files found in {tab} directory. Record data or upload a file above.
                </td>
              </tr>
            ) : (
              currentList.map((f, i) => (
                <tr key={i} className="hover:bg-slate-800/40">
                  <td className="p-3 font-semibold text-white flex items-center gap-2">
                    <FileText size={14} className="text-cyan-400" /> {f.name}
                  </td>
                  <td className="p-3">{(f.size / 1024).toFixed(1)} KB</td>
                  <td className="p-3 text-slate-400">CSV</td>
                  <td className="p-3 text-right">
                    <div className="inline-flex items-center gap-2">
                      <a
                        href={downloadDatasetUrl(tab, f.name)}
                        download={f.name}
                        className="p-1.5 text-cyan-400 hover:text-cyan-300"
                        title="Download CSV"
                      >
                        <Download size={14} />
                      </a>
                      <button
                        onClick={() => handleDelete(f.name)}
                        className="p-1.5 text-rose-400 hover:text-rose-300"
                        title="Delete CSV"
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
