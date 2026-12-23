import { useMemo, useState } from 'react';
import { Plus, Truck } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { DashboardCard, StatusBadge } from '../../components/common/UIPrimitives';
import { DataTable } from '../../components/tables/DataTable';
import { FormInput, SearchBar } from '../../components/forms/FormControls';
import { Modal } from '../../components/common/Modal';
import { formatVolume, formatWeight } from '../../utils/format';

export default function FleetPage() {
  const { vehicles, setVehicles, branchMatches } = useApp();
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('All');
  const [modalOpen, setModalOpen] = useState(false);

  const [form, setForm] = useState({
    regNumber: '',
    model: '',
    type: '24ft Closed Body',
    branch: 'Chennai',
    maxWeightKg: '12000',
    maxVolumeCbm: '46',
  });
  const [errors, setErrors] = useState({});

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return vehicles.filter((v) => {
      if (!branchMatches(v.branch)) return false;
      if (statusFilter !== 'All' && v.status !== statusFilter) return false;
      if (!q) return true;
      return (
        v.regNumber.toLowerCase().includes(q) ||
        v.model.toLowerCase().includes(q) ||
        v.type.toLowerCase().includes(q)
      );
    });
  }, [vehicles, search, statusFilter, branchMatches]);

  const handleAdd = (e) => {
    e.preventDefault();
    const next = {};
    if (!form.regNumber.trim()) next.regNumber = 'Registration number is required.';
    if (!form.model.trim()) next.model = 'Vehicle model is required.';
    if (Number(form.maxWeightKg) <= 0) next.maxWeightKg = 'Enter a positive weight capacity (kg).';
    if (Number(form.maxVolumeCbm) <= 0) next.maxVolumeCbm = 'Enter a positive volume capacity (cbm).';
    setErrors(next);
    if (Object.keys(next).length > 0) return;

    setVehicles((prev) => [
      {
        id: `veh-${Date.now()}`,
        regNumber: form.regNumber.trim().toUpperCase(),
        model: form.model.trim(),
        type: form.type,
        branch: form.branch,
        maxWeightKg: Number(form.maxWeightKg),
        maxVolumeCbm: Number(form.maxVolumeCbm),
        currentWeightKg: 0,
        currentVolumeCbm: 0,
        capacityUtilization: 0,
        timeUtilization: 0,
        status: 'Available',
        lastService: '2026-12-22',
        assignedDriver: 'Unassigned',
      },
      ...prev,
    ]);
    setForm({ regNumber: '', model: '', type: '24ft Closed Body', branch: 'Chennai', maxWeightKg: '12000', maxVolumeCbm: '46' });
    setModalOpen(false);
  };

  const columns = [
    {
      key: 'regNumber',
      header: 'Vehicle',
      render: (r) => (
        <div>
          <div className="font-mono text-xs font-semibold text-slate-900">{r.regNumber}</div>
          <div className="text-[11px] text-slate-500">{r.model}</div>
        </div>
      ),
    },
    { key: 'type', header: 'Body Type', className: 'text-xs text-slate-700 whitespace-nowrap' },
    { key: 'branch', header: 'Branch', className: 'text-xs text-slate-700 whitespace-nowrap' },
    {
      key: 'weightCap',
      header: 'Weight Cap.',
      align: 'right',
      render: (r) => <span className="text-xs text-slate-700">{formatWeight(r.maxWeightKg)}</span>,
    },
    {
      key: 'volCap',
      header: 'Volume Cap.',
      align: 'right',
      render: (r) => <span className="text-xs text-slate-700">{formatVolume(r.maxVolumeCbm)}</span>,
    },
    {
      key: 'capUtil',
      header: 'Capacity Util.',
      align: 'right',
      render: (r) => <span className="text-xs font-semibold text-teal-800">{r.capacityUtilization}%</span>,
    },
    {
      key: 'timeUtil',
      header: 'Time Util.',
      align: 'right',
      render: (r) => <span className="text-xs font-semibold text-violet-700">{r.timeUtilization}%</span>,
    },
    { key: 'assignedDriver', header: 'Driver', className: 'text-xs text-slate-600 whitespace-nowrap' },
    { key: 'status', header: 'Status', render: (r) => <StatusBadge status={r.status} /> },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-slate-500">
            Separate weight (kg/t), volume (cbm), capacity utilization, and time utilization
          </p>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
            Fleet Management
          </h1>
        </div>
        <button
          type="button"
          onClick={() => setModalOpen(true)}
          className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#0b3b42] hover:bg-[#105059] text-white text-xs font-semibold transition-colors"
        >
          <Plus className="w-4 h-4" />
          Add Vehicle
        </button>
      </div>

      <DashboardCard hover={false} className="p-0 overflow-hidden">
        <div className="px-5 py-4 flex flex-wrap items-center justify-between gap-3 border-b border-slate-100">
          <SearchBar value={search} onChange={setSearch} placeholder="Search registration or model..." />
          <div className="flex items-center gap-1 p-1 bg-slate-100 rounded-xl">
            {['All', 'Available', 'On Trip', 'Maintenance'].map((st) => (
              <button
                key={st}
                type="button"
                onClick={() => setStatusFilter(st)}
                className={`px-3 py-1.5 text-xs font-medium rounded-lg whitespace-nowrap transition-colors ${
                  statusFilter === st ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {st}
              </button>
            ))}
          </div>
        </div>
        <DataTable columns={columns} data={filtered} emptyIcon={Truck} />
      </DashboardCard>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Register New Vehicle"
        subtitle="Define separate weight and volume limits for accurate load planning."
      >
        <form onSubmit={handleAdd} className="space-y-4" noValidate>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput
              label="Registration Number"
              value={form.regNumber}
              onChange={(e) => setForm({ ...form, regNumber: e.target.value })}
              placeholder="TN-01-XY-1234"
              error={errors.regNumber}
            />
            <FormInput
              label="Model"
              value={form.model}
              onChange={(e) => setForm({ ...form, model: e.target.value })}
              placeholder="Tata Prima 5530.S"
              error={errors.model}
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput
              label="Body Type"
              as="select"
              value={form.type}
              onChange={(e) => setForm({ ...form, type: e.target.value })}
              options={['32ft Multi-Axle Container', '28ft High-Cube Truck', '24ft Closed Body', '20ft PTL Express Van', '17ft Regional Carrier']}
            />
            <FormInput
              label="Assigned Branch"
              as="select"
              value={form.branch}
              onChange={(e) => setForm({ ...form, branch: e.target.value })}
              options={['Chennai', 'Madurai', 'Coimbatore']}
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput
              label="Max Weight Capacity (kg)"
              type="number"
              value={form.maxWeightKg}
              onChange={(e) => setForm({ ...form, maxWeightKg: e.target.value })}
              error={errors.maxWeightKg}
            />
            <FormInput
              label="Max Volume Capacity (cbm)"
              type="number"
              value={form.maxVolumeCbm}
              onChange={(e) => setForm({ ...form, maxVolumeCbm: e.target.value })}
              error={errors.maxVolumeCbm}
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100">
              Cancel
            </button>
            <button type="submit" className="px-4 py-2 rounded-xl text-xs font-semibold text-white bg-[#0b3b42] hover:bg-[#105059]">
              Save Vehicle
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
