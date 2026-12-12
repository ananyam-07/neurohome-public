import React from 'react';

interface ConfusionMatrixProps {
  matrix: number[][];
  labels?: string[];
}

export const ConfusionMatrix: React.FC<ConfusionMatrixProps> = ({
  matrix,
  labels = ['RELAXED', 'ALERT'],
}) => {
  if (!matrix || matrix.length === 0) return null;

  const total = matrix.flat().reduce((a, b) => a + b, 0) || 1;

  return (
    <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-4">
      <h4 className="text-xs font-semibold tracking-wider text-slate-400 uppercase mb-3">
        CONFUSION MATRIX (VALIDATION)
      </h4>
      <div className="flex flex-col items-center">
        <div className="grid grid-cols-3 gap-2 text-center text-xs font-mono">
          <div className="p-2 text-slate-500 text-[10px]">Actual \ Pred</div>
          {labels.map((l, i) => (
            <div key={i} className="p-2 font-bold text-slate-300 bg-slate-800/50 rounded">
              {l}
            </div>
          ))}

          {matrix.map((row, rIdx) => (
            <React.Fragment key={rIdx}>
              <div className="p-2 font-bold text-slate-300 bg-slate-800/50 rounded flex items-center justify-center">
                {labels[rIdx]}
              </div>
              {row.map((val, cIdx) => {
                const isDiag = rIdx === cIdx;
                const pct = Math.round((val / total) * 100);
                return (
                  <div
                    key={cIdx}
                    className={`p-3 rounded border font-bold text-sm ${
                      isDiag
                        ? 'bg-emerald-500/20 border-emerald-500/40 text-emerald-300'
                        : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
                    }`}
                  >
                    <div>{val}</div>
                    <div className="text-[10px] opacity-70 font-normal">{pct}%</div>
                  </div>
                );
              })}
            </React.Fragment>
          ))}
        </div>
      </div>
    </div>
  );
};
