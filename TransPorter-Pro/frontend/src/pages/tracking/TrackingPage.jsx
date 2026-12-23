import { MapPinOff } from 'lucide-react';
import { DashboardCard, EmptyState } from '../../components/common/UIPrimitives';

export default function TrackingPage() {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-slate-500">
            Real GPS telemetry feed from active dispatched trips
          </p>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
            Live Tracking
          </h1>
        </div>
      </div>

      <DashboardCard hover={false}>
        <EmptyState
          icon={MapPinOff}
          title="Location unavailable"
          description="No active GPS telemetry records exist yet. Last known vehicle coordinates and update timestamps will appear here only when genuine tracking data is received from the backend."
        />
      </DashboardCard>
    </div>
  );
}
