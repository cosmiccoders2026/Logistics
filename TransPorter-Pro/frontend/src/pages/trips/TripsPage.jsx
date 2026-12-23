import { useMemo } from 'react';
import { Route } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { DashboardCard, EmptyState, StatusBadge } from '../../components/common/UIPrimitives';
import { calcPct, formatVolume, formatWeight } from '../../utils/format';

export default function TripsPage() {
  const { trips, branchMatches } = useApp();

  const scopedTrips = useMemo(
    () => trips.filter((t) => branchMatches(t.branch_id || t.branch)),
    [trips, branchMatches],
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-slate-500">Multi-shipment dispatch with separate weight, volume, and time utilization</p>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
            Trip & Dispatch Management
          </h1>
        </div>
      </div>

      {scopedTrips.length === 0 ? (
        <DashboardCard hover={false}>
          <EmptyState
            icon={Route}
            title="No trips created yet."
            description="Multi-shipment trips will appear here once the trips and dispatch API endpoints are enabled."
          />
        </DashboardCard>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {scopedTrips.map((trip, idx) => {
            const wPct = calcPct(trip.loadedWeightKg, trip.maxWeightKg);
            const vPct = calcPct(trip.loadedVolumeCbm, trip.maxVolumeCbm);
            return (
              <DashboardCard key={trip.id} delay={idx * 0.05} className="space-y-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-sm font-bold text-slate-900">{trip.id}</span>
                      <span className="text-xs text-slate-400">·</span>
                      <span className="text-xs text-slate-600">{trip.branch}</span>
                    </div>
                    <p className="mt-1 text-sm font-medium text-slate-800">{trip.route}</p>
                  </div>
                  <StatusBadge status={trip.status} />
                </div>
                <div className="space-y-2.5 text-xs">
                  <div className="flex justify-between">
                    <span className="text-slate-600">Weight ({formatWeight(trip.loadedWeightKg)} / {formatWeight(trip.maxWeightKg)})</span>
                    <span className="font-semibold tabular-nums text-[#0b3b42]">{wPct}%</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-600">Volume ({formatVolume(trip.loadedVolumeCbm)} / {formatVolume(trip.maxVolumeCbm)})</span>
                    <span className="font-semibold tabular-nums text-teal-700">{vPct}%</span>
                  </div>
                </div>
              </DashboardCard>
            );
          })}
        </div>
      )}
    </div>
  );
}
