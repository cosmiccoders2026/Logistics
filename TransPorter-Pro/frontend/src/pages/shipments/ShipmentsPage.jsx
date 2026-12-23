import { useMemo, useState } from 'react';
import { Package, Plus } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { DashboardCard, StatusBadge } from '../../components/common/UIPrimitives';
import { DataTable } from '../../components/tables/DataTable';
import { FormInput, SearchBar } from '../../components/forms/FormControls';
import { Modal } from '../../components/common/Modal';
import { formatInr, formatVolume, formatWeight } from '../../utils/format';

export default function ShipmentsPage() {
  const { shipments, setShipments, hubs, branchMatches } = useApp();
  const [search, setSearch] = useState('');
  const [loadFilter, setLoadFilter] = useState('All');
  const [modalOpen, setModalOpen] = useState(false);

  const [form, setForm] = useState({
    customer: '',
    origin: 'Chennai',
    destination: 'Coimbatore',
    branch: 'Chennai',
    hub: hubs[0]?.name || '',
    loadType: 'PTL',
    weightKg: '3200',
    volumeCbm: '14',
    valueInr: '45000',
  });
  const [errors, setErrors] = useState({});

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return shipments.filter((s) => {
      if (!branchMatches(s.branch)) return false;
      if (loadFilter !== 'All' && s.loadType !== loadFilter) return false;
      if (!q) return true;
      return (
        s.id.toLowerCase().includes(q) ||
        s.customer.toLowerCase().includes(q) ||
        s.origin.toLowerCase().includes(q) ||
        s.destination.toLowerCase().includes(q)
      );
    });
  }, [shipments, search, loadFilter, branchMatches]);

  const handleAdd = (e) => {
    e.preventDefault();
    const next = {};
    if (!form.customer.trim()) next.customer = 'Customer name is required.';
    if (!form.origin.trim()) next.origin = 'Origin is required.';
    if (!form.destination.trim()) next.destination = 'Destination is required.';
    if (Number(form.weightKg) <= 0) next.weightKg = 'Weight must be greater than 0 kg.';
    if (Number(form.volumeCbm) <= 0) next.volumeCbm = 'Volume must be greater than 0 cbm.';
    setErrors(next);
    if (Object.keys(next).length > 0) return;

    setShipments((prev) => [
      {
        id: `SHP-${Math.floor(26200 + Math.random() * 700)}`,
        customer: form.customer.trim(),
        origin: form.origin.trim(),
        destination: form.destination.trim(),
        branch: form.branch,
        hub: form.hub,
        loadType: form.loadType,
        weightKg: Number(form.weightKg),
        volumeCbm: Number(form.volumeCbm),
        valueInr: Number(form.valueInr) || 0,
        tripId: 'Unassigned',
        eta: '2026-12-24 10:00',
        status: 'Pending',
        createdAt: '2026-12-22 19:45',
      },
      ...prev,
    ]);
    setForm({ customer: '', origin: 'Chennai', destination: 'Coimbatore', branch: 'Chennai', hub: hubs[0]?.name || '', loadType: 'PTL', weightKg: '3200', volumeCbm: '14', valueInr: '45000' });
    setModalOpen(false);
  };

  const columns = [
    {
      key: 'id',
      header: 'Shipment',
      render: (r) => (
        <div>
          <div className="font-mono text-xs font-semibold text-slate-900">{r.id}</div>
          <div className="text-[11px] text-slate-500">{r.tripId}</div>
        </div>
      ),
    },
    { key: 'customer', header: 'Customer', className: 'text-xs font-medium text-slate-800 whitespace-nowrap' },
    {
      key: 'route',
      header: 'Origin → Destination',
      render: (r) => (
        <div>
          <div className="text-xs text-slate-800 whitespace-nowrap">{r.origin} → {r.destination}</div>
          <div className="text-[11px] text-slate-500 truncate max-w-[180px]">{r.hub}</div>
        </div>
      ),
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
        <button
          type="button"
          onClick={() => setModalOpen(true)}
          className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#0b3b42] hover:bg-[#105059] text-white text-xs font-semibold transition-colors"
        >
          <Plus className="w-4 h-4" />
          New Shipment
        </button>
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
        <DataTable columns={columns} data={filtered} emptyIcon={Package} />
      </DashboardCard>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Create Shipment" subtitle="Specify FTL or PTL load type with distinct weight and volume metrics.">
        <form onSubmit={handleAdd} className="space-y-4" noValidate>
          <FormInput label="Customer Name" value={form.customer} onChange={(e) => setForm({ ...form, customer: e.target.value })} error={errors.customer} />
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput label="Origin" value={form.origin} onChange={(e) => setForm({ ...form, origin: e.target.value })} error={errors.origin} />
            <FormInput label="Destination" value={form.destination} onChange={(e) => setForm({ ...form, destination: e.target.value })} error={errors.destination} />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput label="Owning Branch" as="select" value={form.branch} onChange={(e) => setForm({ ...form, branch: e.target.value })} options={['Chennai', 'Madurai', 'Coimbatore']} />
            <FormInput label="Load Type" as="select" value={form.loadType} onChange={(e) => setForm({ ...form, loadType: e.target.value })} options={['FTL', 'PTL']} />
          </div>
          <FormInput label="Routing District Hub" as="select" value={form.hub} onChange={(e) => setForm({ ...form, hub: e.target.value })} options={hubs.map((h) => h.name)} />
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <FormInput label="Weight (kg)" type="number" value={form.weightKg} onChange={(e) => setForm({ ...form, weightKg: e.target.value })} error={errors.weightKg} />
            <FormInput label="Volume (cbm)" type="number" value={form.volumeCbm} onChange={(e) => setForm({ ...form, volumeCbm: e.target.value })} error={errors.volumeCbm} />
            <FormInput label="Value (INR)" type="number" value={form.valueInr} onChange={(e) => setForm({ ...form, valueInr: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100">Cancel</button>
            <button type="submit" className="px-4 py-2 rounded-xl text-xs font-semibold text-white bg-[#0b3b42] hover:bg-[#105059]">Create Shipment</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
