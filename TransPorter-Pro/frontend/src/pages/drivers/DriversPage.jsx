import { useMemo, useState } from 'react';
import { Plus, Users } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { DashboardCard, StatusBadge } from '../../components/common/UIPrimitives';
import { DataTable } from '../../components/tables/DataTable';
import { FormInput, SearchBar } from '../../components/forms/FormControls';
import { Modal } from '../../components/common/Modal';

export default function DriversPage() {
  const { drivers, setDrivers, branchMatches } = useApp();
  const [search, setSearch] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({
    name: '',
    phone: '',
    branch: 'Chennai',
    licenseNumber: '',
    licenseExpiry: '2029-12-31',
  });
  const [errors, setErrors] = useState({});

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return drivers.filter((d) => {
      if (!branchMatches(d.branch)) return false;
      if (!q) return true;
      return (
        d.name.toLowerCase().includes(q) ||
        d.employeeId.toLowerCase().includes(q) ||
        d.licenseNumber.toLowerCase().includes(q)
      );
    });
  }, [drivers, search, branchMatches]);

  const handleAdd = (e) => {
    e.preventDefault();
    const next = {};
    if (!form.name.trim()) next.name = 'Driver name is required.';
    if (!form.phone.trim()) next.phone = 'Contact number is required.';
    if (!form.licenseNumber.trim()) next.licenseNumber = 'License number is required.';
    setErrors(next);
    if (Object.keys(next).length > 0) return;

    setDrivers((prev) => [
      {
        id: `drv-${Date.now()}`,
        name: form.name.trim(),
        employeeId: `TP-DRV-${Math.floor(400 + Math.random() * 500)}`,
        branch: form.branch,
        phone: form.phone.trim(),
        licenseNumber: form.licenseNumber.trim().toUpperCase(),
        licenseExpiry: form.licenseExpiry,
        vehicleAssigned: 'Unassigned',
        completedTrips: 0,
        onTimePct: 100,
        status: 'Available',
      },
      ...prev,
    ]);
    setForm({ name: '', phone: '', branch: 'Chennai', licenseNumber: '', licenseExpiry: '2029-12-31' });
    setModalOpen(false);
  };

  const columns = [
    {
      key: 'name',
      header: 'Driver',
      render: (r) => (
        <div>
          <div className="text-xs font-semibold text-slate-900">{r.name}</div>
          <div className="font-mono text-[11px] text-slate-500">{r.employeeId}</div>
        </div>
      ),
    },
    { key: 'branch', header: 'Branch', className: 'text-xs text-slate-700 whitespace-nowrap' },
    { key: 'phone', header: 'Phone', className: 'text-xs text-slate-600 tabular-nums whitespace-nowrap' },
    {
      key: 'license',
      header: 'License & Expiry',
      render: (r) => (
        <div>
          <div className="font-mono text-[11px] text-slate-800">{r.licenseNumber}</div>
          <div className="text-[11px] text-slate-500 tabular-nums">Exp: {r.licenseExpiry}</div>
        </div>
      ),
    },
    { key: 'vehicleAssigned', header: 'Vehicle', className: 'font-mono text-xs text-slate-700 whitespace-nowrap' },
    { key: 'completedTrips', header: 'Trips', align: 'right', className: 'text-xs font-medium text-slate-800' },
    { key: 'onTimePct', header: 'On-Time %', align: 'right', render: (r) => <span className="text-xs font-semibold text-emerald-700">{r.onTimePct}%</span> },
    { key: 'status', header: 'Status', render: (r) => <StatusBadge status={r.status} /> },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-slate-500">Roster, licensing compliance, and shift readiness</p>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
            Driver Management
          </h1>
        </div>
        <button
          type="button"
          onClick={() => setModalOpen(true)}
          className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#0b3b42] hover:bg-[#105059] text-white text-xs font-semibold transition-colors"
        >
          <Plus className="w-4 h-4" />
          Add Driver
        </button>
      </div>

      <DashboardCard hover={false} className="p-0 overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-100">
          <SearchBar value={search} onChange={setSearch} placeholder="Search driver, ID, or license..." />
        </div>
        <DataTable columns={columns} data={filtered} emptyIcon={Users} />
      </DashboardCard>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Onboard Driver" subtitle="Assign branch and record commercial license details.">
        <form onSubmit={handleAdd} className="space-y-4" noValidate>
          <FormInput label="Full Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} error={errors.name} />
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput label="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} placeholder="+91 98400 00000" error={errors.phone} />
            <FormInput label="Branch" as="select" value={form.branch} onChange={(e) => setForm({ ...form, branch: e.target.value })} options={['Chennai', 'Madurai', 'Coimbatore']} />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput label="License Number" value={form.licenseNumber} onChange={(e) => setForm({ ...form, licenseNumber: e.target.value })} error={errors.licenseNumber} />
            <FormInput label="License Expiry" type="date" value={form.licenseExpiry} onChange={(e) => setForm({ ...form, licenseExpiry: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100">
              Cancel
            </button>
            <button type="submit" className="px-4 py-2 rounded-xl text-xs font-semibold text-white bg-[#0b3b42] hover:bg-[#105059]">
              Save Driver
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
