import { useMemo, useState } from 'react';
import { Package } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { DashboardCard, StatusBadge } from '../../components/common/UIPrimitives';
import { DataTable } from '../../components/tables/DataTable';
import { SearchBar } from '../../components/forms/FormControls';
import { formatInr, formatVolume, formatWeight } from '../../utils/format';

export default function ShipmentsPage() {
  const { shipments, branchMatches } = useApp();
  const [search, setSearch] = useState('');
  const [loadFilter, setLoadFilter] = useState('All');

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return shipments.filter((s) => {
      if (!branchMatches(s.branch_id || s.branch)) return false;
      if (loadFilter !== 'All' && s.loadType !== loadFilter) return false;
      if (!q) return true;
      return (
        String(s.tracking_id || s.id).toLowerCase().includes(q) ||
        String(s.customer || '').toLowerCase().includes(q)
      );
    });
  }, [shipments, search, loadFilter, branchMatches]);

  const columns = [
    {
      key: 'id',
      header: 'Shipment',
      render: (r) => <span className="font-mono text-xs font-semibold text-slate-900">{r.tracking_id || r.id}</span>,
    },
    { key: 'customer', header: 'Customer', className: 'text-xs font-medium text-slate-800 whitespace-nowrap' },
    {
      key: 'route',
      header: 'Origin → Destination',
      render: (r) => <span className="text-xs text-slate-800 whitespace-nowrap">{r.origin} → {r.destination}</span>,
    },
    { key: 'loadType', header: 'Load Type', render: (r) => <StatusBadge status={r.loadType} /> },
    { key: 'weight', header: 'Weight', align: 'right', render: (r) => <span className="text-xs text-slate-700">{formatWeight(r.weightKg)}</span> },
    { key: 'volume', header: 'Volume', align: 'right', render: (r) => <span className="text-xs text-slate-700">{formatVolume(r.volumeCbm)}</span> },
    { key: 'value', header: 'Freight Value', align: 'right', render: (r) => <span className="text-xs font-medium text-slate-800">{formatInr(r.valueInr)}</span> },
    { key: 'status', header: 'Status', render: (r) => <StatusBadge status={r.status} /> },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-slate-500">Full Truck Load (FTL) and Part Truck Load (PTL) bookings</p>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
            Shipment Management
          </h1>
        </div>
      </div>

      <DashboardCard hover={false} className="p-0 overflow-hidden">
        <div className="px-5 py-4 flex flex-wrap items-center justify-between gap-3 border-b border-slate-100">
          <SearchBar value={search} onChange={setSearch} placeholder="Search shipment ID or customer..." />
          <div className="flex items-center gap-1 p-1 bg-slate-100 rounded-xl">
            {['All', 'FTL', 'PTL'].map((type) => (
              <button
                key={type}
                type="button"
                onClick={() => setLoadFilter(type)}
                className={`px-3.5 py-1.5 text-xs font-medium rounded-lg whitespace-nowrap transition-colors ${
                  loadFilter === type ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {type}
              </button>
            ))}
          </div>
        </div>
        <DataTable
          columns={columns}
          data={filtered}
          emptyIcon={Package}
          emptyTitle="No shipments available yet."
          emptyDescription="Real shipments will appear here once the shipments backend API is enabled and bookings are created."
        />
      </DashboardCard>
    </div>
  );
}
