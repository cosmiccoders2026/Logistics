import { useMemo } from 'react';
import { Network } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { DashboardCard, StatusBadge } from '../../components/common/UIPrimitives';
import { calcPct, formatVolume, formatWeight } from '../../utils/format';

export default function HubsPage() {
  const { hubs, branchMatches } = useApp();
  const visible = useMemo(
    () => hubs.filter((h) => branchMatches(h.parentBranch)),
    [hubs, branchMatches],
  );

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-medium text-slate-500">
          Physical district sorting & cross-dock hubs — managed separately from Chennai, Madurai & Coimbatore organizational branches
        </p>
        <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
          Distribution Hubs
        </h1>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
        {visible.map((hub, idx) => {
          const wPct = calcPct(hub.currentWeightKg, hub.storageWeightKg);
          const vPct = calcPct(hub.currentVolumeCbm, hub.storageVolumeCbm);
          return (
            <DashboardCard key={hub.id} delay={idx * 0.04} className="space-y-4">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-sky-50 text-sky-800 flex items-center justify-center shrink-0">
                    <Network className="w-5 h-5" />
                  </div>
                  <div>
                    <h2 className="font-display text-sm font-bold text-slate-900">{hub.name}</h2>
                    <p className="text-[11px] text-slate-500">
                      {hub.code} · {hub.district} district
                    </p>
                  </div>
                </div>
                <StatusBadge status={hub.status} />
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs bg-slate-50 rounded-xl p-3">
                <div>
                  <span className="text-slate-500 block">Node Type</span>
                  <span className="font-semibold text-slate-900">{hub.type}</span>
                </div>
                <div>
                  <span className="text-slate-500 block">Parent Branch</span>
                  <span className="font-semibold text-slate-900">{hub.parentBranch}</span>
                </div>
                <div>
                  <span className="text-slate-500 block">Dock Bays</span>
                  <span className="font-semibold text-slate-900 tabular-nums">{hub.occupiedBays} / {hub.dockBays} active</span>
                </div>
                <div>
                  <span className="text-slate-500 block">Supervisor</span>
                  <span className="font-semibold text-slate-900">{hub.supervisor}</span>
                </div>
              </div>

              <div className="space-y-2.5 text-xs">
                <div>
                  <div className="flex justify-between mb-1">
                    <span className="text-slate-600">Weight ({formatWeight(hub.currentWeightKg)} / {formatWeight(hub.storageWeightKg)})</span>
                    <span className="font-semibold tabular-nums text-[#0b3b42]">{wPct}%</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
                    <div className="h-full rounded-full bg-[#0b3b42]" style={{ width: `${wPct}%` }} />
                  </div>
                </div>
                <div>
                  <div className="flex justify-between mb-1">
                    <span className="text-slate-600">Volume ({formatVolume(hub.currentVolumeCbm)} / {formatVolume(hub.storageVolumeCbm)})</span>
                    <span className="font-semibold tabular-nums text-teal-700">{vPct}%</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
                    <div className="h-full rounded-full bg-teal-600" style={{ width: `${vPct}%` }} />
                  </div>
                </div>
              </div>
            </DashboardCard>
          );
        })}
      </div>
    </div>
  );
}
