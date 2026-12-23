import { useMemo, useState } from 'react';
import { CheckCircle2, Clock, CreditCard, IndianRupee } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { DashboardCard, StatCard, StatusBadge } from '../../components/common/UIPrimitives';
import { DataTable } from '../../components/tables/DataTable';
import { SearchBar } from '../../components/forms/FormControls';
import { formatInr } from '../../utils/format';

export default function BillingPage() {
  const { invoices, setInvoices, branchMatches } = useApp();
  const [search, setSearch] = useState('');

  const scoped = useMemo(() => {
    const q = search.trim().toLowerCase();
    return invoices.filter((inv) => {
      if (!branchMatches(inv.branch)) return false;
      if (!q) return true;
      return inv.id.toLowerCase().includes(q) || inv.customer.toLowerCase().includes(q) || inv.shipmentId.toLowerCase().includes(q);
    });
  }, [invoices, search, branchMatches]);

  const paidTotal = scoped.filter((i) => i.status === 'Paid').reduce((s, i) => s + i.amount + i.tax, 0);
  const pendingTotal = scoped.filter((i) => i.status === 'Pending').reduce((s, i) => s + i.amount + i.tax, 0);
  const overdueTotal = scoped.filter((i) => i.status === 'Overdue').reduce((s, i) => s + i.amount + i.tax, 0);

  const markPaid = (id) => {
    setInvoices((prev) => prev.map((inv) => (inv.id === id ? { ...inv, status: 'Paid' } : inv)));
  };

  const columns = [
    {
      key: 'id',
      header: 'Invoice',
      render: (r) => (
        <div>
          <div className="font-mono text-xs font-semibold text-slate-900">{r.id}</div>
          <div className="font-mono text-[11px] text-slate-500">{r.shipmentId}</div>
        </div>
      ),
    },
    { key: 'customer', header: 'Customer', className: 'text-xs font-medium text-slate-800 whitespace-nowrap' },
    { key: 'branch', header: 'Branch', className: 'text-xs text-slate-600 whitespace-nowrap' },
    { key: 'amount', header: 'Subtotal', align: 'right', render: (r) => <span className="text-xs text-slate-700">{formatInr(r.amount)}</span> },
    { key: 'tax', header: 'GST (18%)', align: 'right', render: (r) => <span className="text-xs text-slate-600">{formatInr(r.tax)}</span> },
    { key: 'total', header: 'Total', align: 'right', render: (r) => <span className="text-xs font-semibold text-slate-900">{formatInr(r.amount + r.tax)}</span> },
    { key: 'dueDate', header: 'Due Date', className: 'text-xs text-slate-600 tabular-nums whitespace-nowrap' },
    { key: 'status', header: 'Status', render: (r) => <StatusBadge status={r.status} /> },
    {
      key: 'action',
      header: '',
      align: 'right',
      render: (r) =>
        r.status !== 'Paid' ? (
          <button
            type="button"
            onClick={() => markPaid(r.id)}
            className="text-xs font-semibold text-teal-800 hover:underline whitespace-nowrap"
          >
            Mark Paid
          </button>
        ) : null,
    },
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
        <StatCard label="Collected Revenue" value={paidTotal} prefix="₹" icon={CheckCircle2} accent="mint" subtitle="Paid invoices (demo)" />
        <StatCard label="Pending Receivables" value={pendingTotal} prefix="₹" icon={Clock} accent="amber" subtitle="Awaiting settlement" delay={0.05} />
        <StatCard label="Overdue Balance" value={overdueTotal} prefix="₹" icon={IndianRupee} accent="rose" subtitle="Follow-up required" delay={0.1} />
      </div>

      <DashboardCard hover={false} className="p-0 overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-100">
          <SearchBar value={search} onChange={setSearch} placeholder="Search invoice, shipment, or customer..." />
        </div>
        <DataTable columns={columns} data={scoped} emptyIcon={CreditCard} />
      </DashboardCard>
    </div>
  );
}
