import { useMemo, useState } from 'react';
import { CheckCircle2, Clock, CreditCard, IndianRupee } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { DashboardCard, StatCard, StatusBadge } from '../../components/common/UIPrimitives';
import { DataTable } from '../../components/tables/DataTable';
import { SearchBar } from '../../components/forms/FormControls';
import { formatInr } from '../../utils/format';

export default function BillingPage() {
  const { invoices, branchMatches } = useApp();
  const [search, setSearch] = useState('');

  const scoped = useMemo(() => {
    const q = search.trim().toLowerCase();
    return invoices.filter((inv) => {
      if (!branchMatches(inv.branch_id || inv.branch)) return false;
      if (!q) return true;
      return (
        String(inv.invoice_number || inv.id).toLowerCase().includes(q) ||
        String(inv.customer || '').toLowerCase().includes(q)
      );
    });
  }, [invoices, search, branchMatches]);

  const paidTotal = scoped
    .filter((i) => String(i.status).toUpperCase() === 'PAID')
    .reduce((s, i) => s + Number(i.total_amount || 0), 0);
  const pendingTotal = scoped
    .filter((i) => ['ISSUED', 'PARTIALLY_PAID', 'PENDING'].includes(String(i.status).toUpperCase()))
    .reduce((s, i) => s + Number(i.total_amount || 0), 0);
  const overdueTotal = scoped
    .filter((i) => String(i.status).toUpperCase() === 'OVERDUE')
    .reduce((s, i) => s + Number(i.total_amount || 0), 0);

  const columns = [
    {
      key: 'id',
      header: 'Invoice',
      render: (r) => <span className="font-mono text-xs font-semibold text-slate-900">{r.invoice_number || r.id}</span>,
    },
    { key: 'customer', header: 'Customer', className: 'text-xs font-medium text-slate-800 whitespace-nowrap' },
    { key: 'branch', header: 'Branch', className: 'text-xs text-slate-600 whitespace-nowrap' },
    { key: 'total_amount', header: 'Total', align: 'right', render: (r) => <span className="text-xs font-semibold text-slate-900">{formatInr(r.total_amount)}</span> },
    { key: 'due_date', header: 'Due Date', className: 'text-xs text-slate-600 tabular-nums whitespace-nowrap' },
    { key: 'status', header: 'Status', render: (r) => <StatusBadge status={r.status} /> },
  ];

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-medium text-slate-500">Branch-scoped freight invoices, GST totals, and settlement status</p>
        <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
          Billing & Finance
        </h1>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard label="Collected Revenue" value={paidTotal} prefix="₹" icon={CheckCircle2} accent="mint" subtitle="Paid invoices" />
        <StatCard label="Pending Receivables" value={pendingTotal} prefix="₹" icon={Clock} accent="amber" subtitle="Awaiting settlement" delay={0.05} />
        <StatCard label="Overdue Balance" value={overdueTotal} prefix="₹" icon={IndianRupee} accent="rose" subtitle="Follow-up required" delay={0.1} />
      </div>

      <DashboardCard hover={false} className="p-0 overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-100">
          <SearchBar value={search} onChange={setSearch} placeholder="Search invoice or customer..." />
        </div>
        <DataTable
          columns={columns}
          data={scoped}
          emptyIcon={CreditCard}
          emptyTitle="No invoices generated yet."
          emptyDescription="Invoices and payment balances will appear here once billing records are created."
        />
      </DashboardCard>
    </div>
  );
}
