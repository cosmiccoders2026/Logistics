import { useMemo } from 'react';
import { Link } from 'react-router-dom';
import {
  Area,
  AreaChart,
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
  CheckCircle2,
  Clock,
  IndianRupee,
  Package,
  Route,
  Truck,
} from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { REVENUE_TREND, UTILIZATION_SERIES } from '../../data/mockData';
import { DashboardCard, StatCard, StatusBadge } from '../../components/common/UIPrimitives';
import { ChartCard } from '../../components/charts/ChartCard';
import { DataTable } from '../../components/tables/DataTable';
import { formatInr, formatVolume, formatWeight } from '../../utils/format';

export default function OverviewDashboard() {
  const {
    selectedBranch,
    branchMatches,
    branches,
    vehicles,
    shipments,
    trips,
    notifications,
  } = useApp();

  const scopedShipments = useMemo(
    () => shipments.filter((s) => branchMatches(s.branch)),
    [shipments, selectedBranch],
  );
  const scopedVehicles = useMemo(
    () => vehicles.filter((v) => branchMatches(v.branch)),
    [vehicles, selectedBranch],
  );
  const scopedTrips = useMemo(
    () => trips.filter((t) => branchMatches(t.branch)),
    [trips, selectedBranch],
  );
  const scopedBranches = useMemo(
    () => branches.filter((b) => branchMatches(b.name)),
    [branches, selectedBranch],
  );
  const scopedAlerts = useMemo(
    () => notifications.filter((n) => branchMatches(n.branch)).slice(0, 4),
    [notifications, selectedBranch],
  );

  const revenueSeries = useMemo(() => {
    if (selectedBranch === 'All Branches') return REVENUE_TREND;
    const key = selectedBranch.toLowerCase();
    return REVENUE_TREND.map((row) => ({ month: row.month, value: row[key] }));
  }, [selectedBranch]);

  const totalRevenueLakhs = scopedBranches.reduce((sum, b) => sum + b.monthlyRevenue, 0) / 100000;
  const activeShipments = scopedShipments.filter((s) => s.status === 'In Transit').length;
  const deliveredShipments = scopedShipments.filter((s) => s.status === 'Delivered').length;
  const delayedShipments = scopedShipments.filter((s) => s.status === 'Delayed').length;
  const availableVehicles = scopedVehicles.filter((v) => v.status === 'Available').length;

  const shipmentCols = [
    {
      key: 'id',
      header: 'Shipment',
      render: (r) => <span className="font-mono text-xs font-semibold text-slate-900">{r.id}</span>,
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
            {selectedBranch} · Demonstration dataset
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

      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard label="Total Shipments" value={scopedShipments.length} icon={Package} accent="teal" subtitle="FTL & PTL combined" delay={0.02} />
        <StatCard label="Active Shipments" value={activeShipments} icon={Clock} accent="cyan" subtitle="Currently in transit" delay={0.05} />
        <StatCard label="Delivered Shipments" value={deliveredShipments} icon={CheckCircle2} accent="mint" subtitle="Completed with POD" delay={0.08} />
        <StatCard label="Delayed Shipments" value={delayedShipments} icon={AlertTriangle} accent="rose" subtitle="Requires dispatch attention" delay={0.11} />
        <StatCard label="Total Vehicles" value={scopedVehicles.length} icon={Truck} accent="teal" subtitle={`${scopedBranches.length} branch${scopedBranches.length > 1 ? 'es' : ''} in scope`} delay={0.14} />
        <StatCard label="Available Vehicles" value={availableVehicles} icon={Truck} accent="mint" subtitle="Ready for dispatch" delay={0.17} />
        <StatCard label="Active Trips" value={scopedTrips.length} icon={Route} accent="lavender" subtitle="Multi-shipment manifests" delay={0.2} />
        <StatCard label="Monthly Revenue" value={totalRevenueLakhs} prefix="₹" suffix="L" decimals={1} icon={IndianRupee} accent="cyan" subtitle="Current fiscal month (demo)" delay={0.23} />
      </section>

      <section className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <ChartCard
          title="Revenue Trend"
          subtitle="Monthly freight revenue in ₹ Lakhs (demonstration values)"
          className="xl:col-span-7"
          delay={0.12}
        >
          <div className="h-[260px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={revenueSeries} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                <defs>
                  <linearGradient id="revFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0f766e" stopOpacity={0.28} />
                    <stop offset="95%" stopColor="#0f766e" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="month" tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <Tooltip
                  formatter={(v) => [`₹${Number(v).toFixed(1)} L`, 'Revenue']}
                  contentStyle={{ borderRadius: 12, border: '1px solid #e2e8f0', fontSize: 12 }}
                />
                <Area
                  type="monotone"
                  dataKey={selectedBranch === 'All Branches' ? 'total' : 'value'}
                  stroke="#0b3b42"
                  strokeWidth={2.5}
                  fill="url(#revFill)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard
          title="Branch Performance: Capacity vs Time"
          subtitle="Weight capacity, volume capacity, and time utilization (%)"
          className="xl:col-span-5"
          delay={0.16}
        >
          <div className="h-[260px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={
                  selectedBranch === 'All Branches'
                    ? UTILIZATION_SERIES
                    : UTILIZATION_SERIES.filter((u) => u.branch === selectedBranch)
                }
                margin={{ top: 8, right: 8, left: -16, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="branch" tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={{ borderRadius: 12, border: '1px solid #e2e8f0', fontSize: 12 }} />
                <Bar dataKey="weightUtil" name="Weight %" fill="#0b3b42" radius={[6, 6, 0, 0]} />
                <Bar dataKey="volumeUtil" name="Volume %" fill="#22a699" radius={[6, 6, 0, 0]} />
                <Bar dataKey="timeUtil" name="Time %" fill="#8b7cf6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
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
          <DataTable columns={shipmentCols} data={scopedShipments.slice(0, 6)} />
        </DashboardCard>

        <div className="xl:col-span-4 space-y-5">
          <DashboardCard hover={false} delay={0.2}>
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-display text-[15px] font-bold text-slate-900">Active Trip Summary</h2>
              <Link to="/trips" className="text-xs font-semibold text-teal-800 hover:underline">
                Trips
              </Link>
            </div>
            <div className="space-y-3">
              {scopedTrips.slice(0, 3).map((trip) => (
                <div key={trip.id} className="p-3 rounded-xl bg-slate-50/80 border border-slate-100 space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-semibold text-slate-900">{trip.id}</span>
                    <StatusBadge status={trip.status} />
                  </div>
                  <p className="text-xs text-slate-600 truncate">{trip.route}</p>
                  <div className="flex items-center justify-between text-[11px] text-slate-500 tabular-nums">
                    <span>{trip.shipmentIds.length} shipment(s)</span>
                    <span>{trip.progressPct}% complete</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-slate-200 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-[#0b3b42]"
                      style={{ width: `${trip.progressPct}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </DashboardCard>

          <DashboardCard hover={false} delay={0.24}>
            <h2 className="font-display text-[15px] font-bold text-slate-900 mb-3">Alerts & Notifications</h2>
            <div className="space-y-3">
              {scopedAlerts.map((alert) => (
                <div key={alert.id} className="pb-3 border-b border-slate-100 last:border-0 last:pb-0">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-slate-900">{alert.title}</span>
                    <span className="text-[11px] text-slate-400 shrink-0">{alert.time}</span>
                  </div>
                  <p className="mt-1 text-xs text-slate-600 leading-relaxed">{alert.body}</p>
                </div>
              ))}
            </div>
          </DashboardCard>
        </div>
      </section>
    </div>
  );
}
