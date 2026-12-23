import { useMemo } from 'react';
import { BarChart3, Download, PieChart as PieChartIcon } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { ChartCard } from '../../components/charts/ChartCard';
import { DashboardCard, EmptyState } from '../../components/common/UIPrimitives';

export default function ReportsPage() {
  const { branches, branchPerformance, selectedBranch, selectedBranchId } = useApp();

  const visibleBranches = useMemo(
    () =>
      selectedBranchId === 'ALL'
        ? branches
        : branches.filter((b) => b.id === selectedBranchId),
    [branches, selectedBranchId],
  );

  const utilizationRows = useMemo(
    () =>
      visibleBranches
        .map((b) => {
          const perf = branchPerformance[b.id];
          if (!perf) return null;
          return {
            branch: b.name,
            weightUtil: Number(perf.weight_capacity_utilization_pct || 0),
            volumeUtil: Number(perf.volume_capacity_utilization_pct || 0),
            vehicles: Number(perf.total_vehicles || 0),
            revenue: Number(perf.total_invoiced_revenue || 0),
          };
        })
        .filter(Boolean),
    [visibleBranches, branchPerformance],
  );

  const exportCsv = () => {
    if (utilizationRows.length === 0) return;
    const headers = ['Branch', 'Vehicles', 'WeightCapUtilPct', 'VolumeCapUtilPct', 'TotalInvoicedRevenueINR'];
    const rows = utilizationRows.map((r) =>
      [r.branch, r.vehicles, r.weightUtil, r.volumeUtil, r.revenue].join(','),
    );
    const blob = new Blob([[headers.join(','), ...rows].join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `transporter-pro-branch-report-${selectedBranch.toLowerCase().replace(/\s+/g, '-')}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-slate-500">Branch revenue, FTL vs PTL mix, and capacity utilization</p>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
            Reports & Analytics
          </h1>
        </div>
        <button
          type="button"
          onClick={exportCsv}
          disabled={utilizationRows.length === 0}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#0b3b42] hover:bg-[#105059] disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-semibold transition-colors"
        >
          <Download className="w-4 h-4" />
          Export CSV Report
        </button>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <ChartCard
          title="Revenue by Branch (₹)"
          subtitle="Monthly comparative breakdown across operating branches"
          className="xl:col-span-8"
        >
          <EmptyState
            icon={BarChart3}
            title="No revenue data available yet."
            description="Comparative branch revenue charts will populate once real invoices are issued."
          />
        </ChartCard>

        <ChartCard
          title="Shipment Load Mix"
          subtitle="Share of FTL vs PTL bookings"
          className="xl:col-span-4"
          delay={0.08}
        >
          <EmptyState
            icon={PieChartIcon}
            title="No shipment data available yet."
            description="FTL vs PTL distribution will appear once shipments are recorded."
          />
        </ChartCard>
      </div>

      <DashboardCard hover={false} className="overflow-x-auto p-0">
        <div className="px-5 py-4 border-b border-slate-100">
          <h2 className="font-display text-[15px] font-bold text-slate-900">Branch Utilization Comparison</h2>
          <p className="text-xs text-slate-500">Physical capacity utilization aggregated from live branch metrics</p>
        </div>
        {utilizationRows.length === 0 ? (
          <EmptyState
            icon={BarChart3}
            title="No branch metrics available yet."
            description="Branch utilization summaries will appear once branches and trips are active."
          />
        ) : (
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-100 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                <th className="py-3 px-5">Branch</th>
                <th className="py-3 px-5 text-right">Vehicles</th>
                <th className="py-3 px-5 text-right">Weight Cap. %</th>
                <th className="py-3 px-5 text-right">Volume Cap. %</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {utilizationRows.map((row) => (
                <tr key={row.branch}>
                  <td className="py-3 px-5 font-semibold text-slate-900">{row.branch}</td>
                  <td className="py-3 px-5 text-right tabular-nums text-slate-700">{row.vehicles}</td>
                  <td className="py-3 px-5 text-right tabular-nums text-[#0b3b42] font-medium">{row.weightUtil}%</td>
                  <td className="py-3 px-5 text-right tabular-nums text-teal-700 font-medium">{row.volumeUtil}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </DashboardCard>
    </div>
  );
}
