import { useMemo } from 'react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  AlertTriangle,
  ArrowUpRight,
  BarChart3,
  Bell,
  CheckCircle2,
  Clock,
  IndianRupee,
  Package,
  Route,
  Truck,
} from 'lucide-react';
import { useApp } from '../../context/AppContext';
import {
  ApiErrorBanner,
  DashboardCard,
  EmptyState,
  StatCard,
  StatusBadge,
} from '../../components/common/UIPrimitives';
import { ChartCard } from '../../components/charts/ChartCard';
import { DataTable } from '../../components/tables/DataTable';
import { formatVolume, formatWeight } from '../../utils/format';

export default function OverviewDashboard() {
  const {
    isAuthenticated,
    selectedBranch,
    selectedBranchId,
    branches,
    branchPerformance,
    vehicles,
    shipments,
    trips,
    notifications,
    errors,
    refreshBranches,
  } = useApp();

  const scopedBranches = useMemo(
    () =>
      selectedBranchId === 'ALL'
        ? branches
        : branches.filter((b) => b.id === selectedBranchId),
    [branches, selectedBranchId],
  );

  const scopedMetrics = useMemo(() => {
    const perfRows = scopedBranches
      .map((b) => branchPerformance[b.id])
      .filter(Boolean);
    if (perfRows.length === 0) {
      return {
        totalShipments: shipments.length,
        activeShipments: 0,
        deliveredShipments: 0,
        delayedShipments: 0,
        totalVehicles: vehicles.length,
        availableVehicles: vehicles.filter((v) => v.status === 'AVAILABLE').length,
        activeTrips: trips.length,
        totalRevenue: 0,
      };
    }
    return perfRows.reduce(
      (acc, p) => ({
        totalShipments: acc.totalShipments + Number(p.total_shipments || 0),
        activeShipments: acc.activeShipments + Math.max(0, Number(p.total_shipments || 0) - Number(p.delivered_shipments || 0) - Number(p.delayed_shipments || 0)),
        deliveredShipments: acc.deliveredShipments + Number(p.delivered_shipments || 0),
        delayedShipments: acc.delayedShipments + Number(p.delayed_shipments || 0),
        totalVehicles: acc.totalVehicles + Number(p.total_vehicles || 0),
        availableVehicles: acc.availableVehicles + Number(p.available_vehicles || 0),
        activeTrips: acc.activeTrips + Number(p.active_trips || 0),
        totalRevenue: acc.totalRevenue + Number(p.total_invoiced_revenue || 0),
      }),
      {
        totalShipments: 0,
        activeShipments: 0,
        deliveredShipments: 0,
        delayedShipments: 0,
        totalVehicles: 0,
        availableVehicles: 0,
        activeTrips: 0,
        totalRevenue: 0,
      },
    );
  }, [scopedBranches, branchPerformance, shipments.length, vehicles, trips.length]);

  const utilizationSeries = useMemo(
    () =>
      scopedBranches
        .map((b) => {
          const p = branchPerformance[b.id];
          if (!p) return null;
          return {
            branch: b.name,
            weightUtil: Number(p.weight_capacity_utilization_pct || 0),
            volumeUtil: Number(p.volume_capacity_utilization_pct || 0),
          };
        })
        .filter(Boolean),
    [scopedBranches, branchPerformance],
  );

  const shipmentCols = [
    {
      key: 'id',
      header: 'Shipment',
      render: (r) => <span className="font-mono text-xs font-semibold text-slate-900">{r.tracking_id || r.id}</span>,
    },
    { key: 'customer', header: 'Customer', className: 'font-medium text-slate-800 whitespace-nowrap' },
    {
      key: 'route',
      header: 'Route',
      render: (r) => (
        <span className="text-xs text-slate-600 whitespace-nowrap">
          {r.origin} → {r.destination}
        </span>
      ),
    },
    { key: 'loadType', header: 'Type', render: (r) => <StatusBadge status={r.loadType} /> },
    {
      key: 'weight',
      header: 'Load',
      align: 'right',
      render: (r) => (
        <span className="text-xs text-slate-600 whitespace-nowrap">
          {formatWeight(r.weightKg)} / {formatVolume(r.volumeCbm)}
        </span>
      ),
    },
    { key: 'status', header: 'Status', render: (r) => <StatusBadge status={r.status} /> },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-slate-500">
            {selectedBranch} · {isAuthenticated ? 'Live workspace data' : 'Sign in to load branch metrics'}
          </p>
          <h1 className="mt-1 font-display text-2xl sm:text-[28px] font-bold tracking-tight text-slate-900">
            Operations Overview
          </h1>
        </div>
        <Link
          to="/shipments"
          className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#0b3b42] hover:bg-[#105059] text-white text-xs font-semibold transition-colors whitespace-nowrap"
        >
          Manage Shipments
          <ArrowUpRight className="w-3.5 h-3.5" />
        </Link>
      </div>

      <ApiErrorBanner message={errors.branches} onRetry={refreshBranches} />

      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard label="Total Shipments" value={scopedMetrics.totalShipments} icon={Package} accent="teal" subtitle="FTL & PTL combined" delay={0.02} />
        <StatCard label="Active Shipments" value={scopedMetrics.activeShipments} icon={Clock} accent="cyan" subtitle="Currently in transit" delay={0.05} />
        <StatCard label="Delivered Shipments" value={scopedMetrics.deliveredShipments} icon={CheckCircle2} accent="mint" subtitle="Completed with POD" delay={0.08} />
        <StatCard label="Delayed Shipments" value={scopedMetrics.delayedShipments} icon={AlertTriangle} accent="rose" subtitle="Requires dispatch attention" delay={0.11} />
        <StatCard label="Total Vehicles" value={scopedMetrics.totalVehicles} icon={Truck} accent="teal" subtitle={`${scopedBranches.length} branch${scopedBranches.length === 1 ? '' : 'es'} in scope`} delay={0.14} />
        <StatCard label="Available Vehicles" value={scopedMetrics.availableVehicles} icon={Truck} accent="mint" subtitle="Ready for dispatch" delay={0.17} />
        <StatCard label="Active Trips" value={scopedMetrics.activeTrips} icon={Route} accent="lavender" subtitle="Multi-shipment manifests" delay={0.2} />
        <StatCard label="Total Revenue" value={scopedMetrics.totalRevenue} prefix="₹" icon={IndianRupee} accent="cyan" subtitle="Invoiced revenue" delay={0.23} />
      </section>

      <section className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <ChartCard
          title="Revenue Trend"
          subtitle="Monthly freight revenue from issued invoices"
          className="xl:col-span-7"
          delay={0.12}
        >
          <EmptyState
            icon={BarChart3}
            title="No revenue data available yet."
            description="Revenue trends will appear here once invoices are generated through billing workflows."
          />
        </ChartCard>

        <ChartCard
          title="Branch Performance: Capacity Utilization"
          subtitle="Weight and volume utilization from active trips (%)"
          className="xl:col-span-5"
          delay={0.16}
        >
          {utilizationSeries.length === 0 ? (
            <EmptyState
              icon={Truck}
              title="No branch performance data yet."
              description="Register branches, vehicles, and trips to view real utilization metrics."
            />
          ) : (
            <div className="h-[260px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={utilizationSeries} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                  <XAxis dataKey="branch" tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={{ borderRadius: 12, border: '1px solid #e2e8f0', fontSize: 12 }} />
                  <Bar dataKey="weightUtil" name="Weight %" fill="#0b3b42" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="volumeUtil" name="Volume %" fill="#22a699" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </ChartCard>
      </section>

      <section className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <DashboardCard className="xl:col-span-8 p-0 overflow-hidden" hover={false} delay={0.18}>
          <div className="px-5 py-4 flex items-center justify-between border-b border-slate-100">
            <div>
              <h2 className="font-display text-[15px] font-bold text-slate-900">Recent Shipment Activity</h2>
              <p className="text-xs text-slate-500">Latest FTL and PTL bookings with weight and volume</p>
            </div>
            <Link to="/shipments" className="text-xs font-semibold text-teal-800 hover:underline whitespace-nowrap">
              View all
            </Link>
          </div>
          <DataTable
            columns={shipmentCols}
            data={shipments}
            emptyIcon={Package}
            emptyTitle="No shipments available yet."
            emptyDescription="Shipments will appear here once created through the Shipments module."
          />
        </DashboardCard>

        <div className="xl:col-span-4 space-y-5">
          <DashboardCard hover={false} delay={0.2}>
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-display text-[15px] font-bold text-slate-900">Active Trip Summary</h2>
              <Link to="/trips" className="text-xs font-semibold text-teal-800 hover:underline">
                Trips
              </Link>
            </div>
            <EmptyState
              icon={Route}
              title="No trips created yet."
              description="Dispatched multi-shipment trips will be summarized here."
            />
          </DashboardCard>

          <DashboardCard hover={false} delay={0.24}>
            <h2 className="font-display text-[15px] font-bold text-slate-900 mb-3">Alerts & Notifications</h2>
            {notifications.length === 0 ? (
              <EmptyState
                icon={Bell}
                title="You're all caught up."
                description="No operational alerts have been recorded."
              />
            ) : (
              <div className="space-y-3">
                {notifications.slice(0, 4).map((alert) => (
                  <div key={alert.id} className="pb-3 border-b border-slate-100 last:border-0 last:pb-0">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-slate-900">{alert.title}</span>
                      <span className="text-[11px] text-slate-400 shrink-0">{alert.time}</span>
                    </div>
                    <p className="mt-1 text-xs text-slate-600 leading-relaxed">{alert.body}</p>
                  </div>
                ))}
              </div>
            )}
          </DashboardCard>
        </div>
      </section>
    </div>
  );
}
