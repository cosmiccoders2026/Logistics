import { useMemo, useState } from 'react';
import { CheckCircle2, Compass, Play } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { OPTIMIZATION_CANDIDATES } from '../../data/mockData';
import { DashboardCard } from '../../components/common/UIPrimitives';
import { formatVolume, formatWeight } from '../../utils/format';

export default function OptimizationPage() {
  const { branchMatches } = useApp();
  const [applied, setApplied] = useState([]);
  const [lastRun, setLastRun] = useState('Not executed in this session');

  const candidates = useMemo(
    () => OPTIMIZATION_CANDIDATES.filter((c) => branchMatches(c.branch)),
    [branchMatches],
  );

  const handleRun = () => {
    setLastRun(`Deterministic pass completed at ${new Date().toLocaleTimeString()}`);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-slate-500">
            Rule-based deterministic consolidation & routing preview (no AI/ML) · Runs asynchronously in backend worker
          </p>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
            Shipment Optimization
          </h1>
        </div>
        <button
          type="button"
          onClick={handleRun}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#0b3b42] hover:bg-[#105059] text-white text-xs font-semibold transition-colors"
        >
          <Play className="w-3.5 h-3.5" />
          Run Deterministic Preview
        </button>
      </div>

      <DashboardCard hover={false} className="flex flex-wrap items-center justify-between gap-3 py-3.5 px-5 bg-teal-50/60 border-teal-200/70">
        <div className="flex items-center gap-2.5 text-xs text-teal-950 font-medium">
          <Compass className="w-4 h-4 text-teal-800 shrink-0" />
          <span>Backend solver boundary: <span className="font-mono">backend/app/modules/optimization/engine.py</span></span>
        </div>
        <span className="text-xs text-teal-900/80">{lastRun}</span>
      </DashboardCard>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {candidates.map((cand, idx) => {
          const isApplied = applied.includes(cand.id);
          return (
            <DashboardCard key={cand.id} delay={idx * 0.06} className="flex flex-col justify-between gap-4">
              <div className="space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs font-bold text-slate-900">{cand.id}</span>
                  <span className="text-xs font-medium text-emerald-700">Save ~{cand.estimatedSavingKm} km</span>
                </div>
                <h2 className="font-display text-base font-bold text-slate-900">{cand.corridor}</h2>
                <p className="text-xs text-slate-500">{cand.method}</p>

                <div className="space-y-1.5 pt-2">
                  <div className="text-[11px] font-semibold text-slate-600">Shipments to consolidate</div>
                  {cand.shipments.map((s) => (
                    <div key={s} className="text-xs font-mono text-slate-800 bg-slate-50 rounded-lg px-2.5 py-1.5">
                      {s}
                    </div>
                  ))}
                </div>

                <div className="grid grid-cols-2 gap-2.5 pt-2 text-xs">
                  <div className="p-2.5 rounded-xl bg-slate-50">
                    <span className="text-slate-500 block text-[11px]">Projected Weight</span>
                    <span className="font-semibold text-slate-900 tabular-nums">
                      {formatWeight(cand.combinedWeightKg)} ({cand.projectedWeightUtil}%)
                    </span>
                  </div>
                  <div className="p-2.5 rounded-xl bg-slate-50">
                    <span className="text-slate-500 block text-[11px]">Projected Volume</span>
                    <span className="font-semibold text-slate-900 tabular-nums">
                      {formatVolume(cand.combinedVolumeCbm)} ({cand.projectedVolumeUtil}%)
                    </span>
                  </div>
                </div>
                <div className="text-xs text-slate-600">
                  Target vehicle: <span className="font-mono font-medium text-slate-900">{cand.recommendedVehicle}</span>
                </div>
              </div>

              <button
                type="button"
                onClick={() => setApplied((prev) => (isApplied ? prev : [...prev, cand.id]))}
                className={`w-full inline-flex items-center justify-center gap-1.5 py-2.5 rounded-xl text-xs font-semibold transition-colors ${
                  isApplied
                    ? 'bg-emerald-50 text-emerald-800'
                    : 'bg-slate-900 hover:bg-[#0b3b42] text-white'
                }`}
              >
                {isApplied ? (
                  <>
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    Queued for Trip Planning
                  </>
                ) : (
                  'Approve Consolidation Plan'
                )}
              </button>
            </DashboardCard>
          );
        })}
      </div>
    </div>
  );
}
