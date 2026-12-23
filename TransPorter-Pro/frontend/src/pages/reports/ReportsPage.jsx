import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Download } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { REVENUE_TREND, SHIPMENT_MIX, UTILIZATION_SERIES } from '../../data/mockData';
import { ChartCard } from '../../components/charts/ChartCard';
import { DashboardCard } from '../../components/common/UIPrimitives';

export default function ReportsPage() {
  const { branches, selectedBranch, branchMatches } = useApp();
  const visibleBranches = branches.filter((b) => branchMatches(b.name));

  const exportCsv = () => {
    const headers = ['Branch', 'Region', 'Vehicles', 'ActiveTrips', 'OnTimeRate', 'CapacityUtil', 'TimeUtil', 'MonthlyRevenueINR'];
    const rows = visibleBranches.map((b) =>
      [b.name, b.region, b.vehicleCount, b.activeTrips, b.onTimeRate, b.capacityUtilization, b.timeUtilization, b.monthlyRevenue].join(','),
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
          <p className="text-xs font-medium text-slate-500">Branch revenue, FTL vs PTL mix, and capacity vs time utilization</p>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
            Reports & Analytics
          </h1>
        </div>
        <button
          type="button"
          onClick={exportCsv}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#0b3b42] hover:bg-[#105059] text-white text-xs font-semibold transition-colors"
        >
          <Download className="w-4 h-4" />
          Export CSV Report
        </button>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <ChartCard
          title="Revenue by Branch (₹ Lakhs)"
          subtitle="Monthly comparative breakdown across operating branches"
          className="xl:col-span-8"
        >
          <div className="h-[280px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={REVENUE_TREND} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="month" tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={{ borderRadius: 12, border: '1px solid #e2e8f0', fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="chennai" name="Chennai" fill="#0b3b42" radius={[5, 5, 0, 0]} />
                <Bar dataKey="coimbatore" name="Coimbatore" fill="#22a699" radius={[5, 5, 0, 0]} />
                <Bar dataKey="madurai" name="Madurai" fill="#8b7cf6" radius={[5, 5, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard
          title="Shipment Load Mix"
          subtitle="Share of FTL vs PTL bookings"
          className="xl:col-span-4"
          delay={0.08}
        >
          <div className="h-[280px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={SHIPMENT_MIX} dataKey="value" nameKey="name" innerRadius={64} outerRadius={96} paddingAngle={4}>
                  {SHIPMENT_MIX.map((entry) => (
                    <Cell key={entry.name} fill={entry.fill} />
                  ))}
                </Pie>
                <Tooltip formatter={(v) => [`${v}%`, 'Share']} contentStyle={{ borderRadius: 12, fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      <DashboardCard hover={false} className="overflow-x-auto p-0">
        <div className="px-5 py-4 border-b border-slate-100">
          <h2 className="font-display text-[15px] font-bold text-slate-900">Branch Utilization Comparison</h2>
          <p className="text-xs text-slate-500">Physical capacity (weight & volume) reported distinctly from vehicle time utilization</p>
        </div>
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-slate-100 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              <th className="py-3 px-5">Branch</th>
              <th className="py-3 px-5 text-right">Weight Cap. %</th>
              <th className="py-3 px-5 text-right">Volume Cap. %</th>
              <th className="py-3 px-5 text-right">Time Util. %</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 text-sm">
            {UTILIZATION_SERIES.filter((u) => branchMatches(u.branch)).map((row) => (
              <tr key={row.branch}>
                <td className="py-3 px-5 font-semibold text-slate-900">{row.branch}</td>
                <td className="py-3 px-5 text-right tabular-nums text-[#0b3b42] font-medium">{row.weightUtil}%</td>
                <td className="py-3 px-5 text-right tabular-nums text-teal-700 font-medium">{row.volumeUtil}%</td>
                <td className="py-3 px-5 text-right tabular-nums text-violet-700 font-medium">{row.timeUtil}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </DashboardCard>
    </div>
  );
}
