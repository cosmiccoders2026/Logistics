import { useMemo, useState } from 'react';
import { Plus, Truck } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { extractApiErrorMessage } from '../../services/apiClient';
import { transporterApi } from '../../services/transporterApi';
import {
  ApiErrorBanner,
  DashboardCard,
  LoadingSkeleton,
  StatusBadge,
} from '../../components/common/UIPrimitives';
import { DataTable } from '../../components/tables/DataTable';
import { FormInput, SearchBar } from '../../components/forms/FormControls';
import { Modal } from '../../components/common/Modal';
import { formatVolume, formatWeight } from '../../utils/format';

const STATUS_TABS = [
  { key: 'ALL', label: 'All' },
  { key: 'AVAILABLE', label: 'Available' },
  { key: 'ASSIGNED', label: 'Assigned' },
  { key: 'ON_TRIP', label: 'On Trip' },
  { key: 'MAINTENANCE', label: 'Maintenance' },
];

export default function FleetPage() {
  const {
    canManageResources,
    branches,
    vehicles,
    loading,
    errors,
    refreshFleet,
    user,
  } = useApp();

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [modalOpen, setModalOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [apiError, setApiError] = useState(null);

  const [form, setForm] = useState({
    registration_number: '',
    model: '',
    body_type: '',
    branch_id: '',
    max_weight_kg: '',
    max_volume_cbm: '',
  });
  const [formErrors, setFormErrors] = useState({});

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return vehicles.filter((v) => {
      if (statusFilter !== 'ALL' && v.status !== statusFilter) return false;
      if (!q) return true;
      return (
        v.registration_number.toLowerCase().includes(q) ||
        v.model.toLowerCase().includes(q) ||
        v.body_type.toLowerCase().includes(q)
      );
    });
  }, [vehicles, search, statusFilter]);

  const openModal = () => {
    setApiError(null);
    setForm((prev) => ({
      ...prev,
      branch_id: prev.branch_id || user?.branchId || branches[0]?.id || '',
    }));
    setModalOpen(true);
  };

  const handleAdd = async (e) => {
    e.preventDefault();
    setApiError(null);
    const next = {};
    if (!form.registration_number.trim()) next.registration_number = 'Registration number is required.';
    if (!form.model.trim()) next.model = 'Vehicle model is required.';
    if (!form.body_type.trim()) next.body_type = 'Body type is required.';
    if (!form.branch_id) next.branch_id = 'Select a branch.';
    if (Number(form.max_weight_kg) <= 0) next.max_weight_kg = 'Enter a positive weight capacity (kg).';
    if (Number(form.max_volume_cbm) <= 0) next.max_volume_cbm = 'Enter a positive volume capacity (cbm).';
    setFormErrors(next);
    if (Object.keys(next).length > 0) return;

    setSubmitting(true);
    try {
      await transporterApi.fleet.create({
        branch_id: form.branch_id,
        registration_number: form.registration_number.trim().toUpperCase(),
        model: form.model.trim(),
        body_type: form.body_type.trim(),
        max_weight_kg: Number(form.max_weight_kg),
        max_volume_cbm: Number(form.max_volume_cbm),
      });
      setForm({
        registration_number: '',
        model: '',
        body_type: '',
        branch_id: user?.branchId || branches[0]?.id || '',
        max_weight_kg: '',
        max_volume_cbm: '',
      });
      setModalOpen(false);
      await refreshFleet();
    } catch (err) {
      setApiError(extractApiErrorMessage(err, 'Unable to register vehicle.'));
    } finally {
      setSubmitting(false);
    }
  };

  const columns = [
    {
      key: 'registration_number',
      header: 'Vehicle',
      render: (r) => (
        <div>
          <div className="font-mono text-xs font-semibold text-slate-900">{r.registration_number}</div>
          <div className="text-[11px] text-slate-500">{r.model}</div>
        </div>
      ),
    },
    { key: 'body_type', header: 'Body Type', className: 'text-xs text-slate-700 whitespace-nowrap' },
    {
      key: 'branch_name',
      header: 'Branch',
      render: (r) => <span className="text-xs text-slate-700 whitespace-nowrap">{r.branch_name || '—'}</span>,
    },
    {
      key: 'max_weight_kg',
      header: 'Weight Cap.',
      align: 'right',
      render: (r) => <span className="text-xs text-slate-700">{formatWeight(r.max_weight_kg)}</span>,
    },
    {
      key: 'max_volume_cbm',
      header: 'Volume Cap.',
      align: 'right',
      render: (r) => <span className="text-xs text-slate-700">{formatVolume(r.max_volume_cbm)}</span>,
    },
    {
      key: 'driver',
      header: 'Assigned Driver',
      render: (r) => (
        <span className="text-xs text-slate-600 whitespace-nowrap">
          {r.active_assignment?.driver_name || 'Unassigned'}
        </span>
      ),
    },
    {
      key: 'last_service_date',
      header: 'Last Service',
      render: (r) => <span className="text-xs text-slate-600 tabular-nums whitespace-nowrap">{r.last_service_date || '—'}</span>,
    },
    { key: 'status', header: 'Status', render: (r) => <StatusBadge status={r.status} /> },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-slate-500">
            Vehicle registry with separate weight (kg/t) and volume (cbm) capacities
          </p>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
            Fleet Management
          </h1>
        </div>
        {canManageResources ? (
          <button
            type="button"
            onClick={openModal}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#0b3b42] hover:bg-[#105059] text-white text-xs font-semibold transition-colors"
          >
            <Plus className="w-4 h-4" />
            Add Vehicle
          </button>
        ) : null}
      </div>

      <ApiErrorBanner message={errors.fleet} onRetry={refreshFleet} />

      <DashboardCard hover={false} className="p-0 overflow-hidden">
        <div className="px-5 py-4 flex flex-wrap items-center justify-between gap-3 border-b border-slate-100">
          <SearchBar value={search} onChange={setSearch} placeholder="Search registration or model..." />
          <div className="flex items-center gap-1 p-1 bg-slate-100 rounded-xl overflow-x-auto">
            {STATUS_TABS.map((tab) => (
              <button
                key={tab.key}
                type="button"
                onClick={() => setStatusFilter(tab.key)}
                className={`px-3 py-1.5 text-xs font-medium rounded-lg whitespace-nowrap transition-colors ${
                  statusFilter === tab.key ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>
        {loading.fleet ? (
          <div className="p-5">
            <LoadingSkeleton rows={5} />
          </div>
        ) : (
          <DataTable
            columns={columns}
            data={filtered}
            emptyIcon={Truck}
            emptyTitle="No vehicles registered yet."
            emptyDescription="Register vehicles in your branch to begin trip planning and driver assignments."
          />
        )}
      </DashboardCard>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Register New Vehicle"
        subtitle="Define separate weight and volume limits for accurate load planning."
      >
        <form onSubmit={handleAdd} className="space-y-4" noValidate>
          <ApiErrorBanner message={apiError} />
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput
              label="Registration Number"
              value={form.registration_number}
              onChange={(e) => setForm({ ...form, registration_number: e.target.value })}
              error={formErrors.registration_number}
            />
            <FormInput
              label="Model"
              value={form.model}
              onChange={(e) => setForm({ ...form, model: e.target.value })}
              error={formErrors.model}
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput
              label="Body Type"
              value={form.body_type}
              onChange={(e) => setForm({ ...form, body_type: e.target.value })}
              error={formErrors.body_type}
            />
            <FormInput
              label="Assigned Branch"
              as="select"
              value={form.branch_id}
              onChange={(e) => setForm({ ...form, branch_id: e.target.value })}
              options={[{ value: '', label: 'Select branch...' }, ...branches.map((b) => ({ value: b.id, label: b.name }))]}
              error={formErrors.branch_id}
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput
              label="Max Weight Capacity (kg)"
              type="number"
              value={form.max_weight_kg}
              onChange={(e) => setForm({ ...form, max_weight_kg: e.target.value })}
              error={formErrors.max_weight_kg}
            />
            <FormInput
              label="Max Volume Capacity (cbm)"
              type="number"
              value={form.max_volume_cbm}
              onChange={(e) => setForm({ ...form, max_volume_cbm: e.target.value })}
              error={formErrors.max_volume_cbm}
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100">
              Cancel
            </button>
            <button type="submit" disabled={submitting} className="px-4 py-2 rounded-xl text-xs font-semibold text-white bg-[#0b3b42] hover:bg-[#105059] disabled:opacity-60">
              {submitting ? 'Saving...' : 'Save Vehicle'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
