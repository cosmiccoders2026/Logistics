import { Compass } from 'lucide-react';
import { DashboardCard, EmptyState } from '../../components/common/UIPrimitives';

export default function OptimizationPage() {
  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-medium text-slate-500">
          Rule-based deterministic consolidation and route planning
        </p>
        <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
          Shipment Optimization
        </h1>
      </div>

      <DashboardCard hover={false}>
        <EmptyState
          icon={Compass}
          title="No optimization plans available yet."
          description="Consolidation recommendations will appear here once pending shipments and the backend optimization API are available."
        />
      </DashboardCard>
    </div>
  );
}
