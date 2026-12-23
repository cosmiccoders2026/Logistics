import { useMemo, useState } from 'react';
import { Plus, Users } from 'lucide-react';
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

export default function DriversPage() {
  const {
    canManageResources,
    branches,
    drivers,
    loading,
    errors,
    refreshDrivers,
    user,
  } = useApp();

  const [search, setSearch] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [apiError, setApiError] = useState(null);
  const [form, setForm] = useState({
    branch_id: '',
    employee_code: '',
    full_name: '',
    phone: '',
    license_number: '',
    license_expiry_date: '',
  });
  const [formErrors, setFormErrors] = useState({});

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return drivers.filter((d) => {
      if (!q) return true;
      return (
        d.full_name.toLowerCase().includes(q) ||
        d.employee_code.toLowerCase().includes(q) ||
        d.license_number.toLowerCase().includes(q)
      );
    });
  }, [drivers, search]);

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
    if (!form.branch_id) next.branch_id = 'Select a branch.';
    if (!form.employee_code.trim()) next.employee_code = 'Employee code is required.';
    if (!form.full_name.trim()) next.full_name = 'Driver name is required.';
    if (!form.phone.trim()) next.phone = 'Contact number is required.';
    if (!form.license_number.trim()) next.license_number = 'License number is required.';
    if (!form.license_expiry_date) next.license_expiry_date = 'License expiry date is required.';
    setFormErrors(next);
    if (Object.keys(next).length > 0) return;

    setSubmitting(true);
    try {
      await transporterApi.drivers.create({
        branch_id: form.branch_id,
        employee_code: form.employee_code.trim().toUpperCase(),
        full_name: form.full_name.trim(),
        phone: form.phone.trim(),
        license_number: form.license_number.trim().toUpperCase(),
        license_expiry_date: form.license_expiry_date,
      });
      setForm({
        branch_id: user?.branchId || branches[0]?.id || '',
        employee_code: '',
        full_name: '',
        phone: '',
        license_number: '',
        license_expiry_date: '',
      });
      setModalOpen(false);
      await refreshDrivers();
    } catch (err) {
      setApiError(extractApiErrorMessage(err, 'Unable to onboard driver.'));
    } finally {
      setSubmitting(false);
    }
  };

  const columns = [
    {
      key: 'full_name',
      header: 'Driver',
      render: (r) => (
        <div>
          <div className="text-xs font-semibold text-slate-900">{r.full_name}</div>
          <div className="font-mono text-[11px] text-slate-500">{r.employee_code}</div>
        </div>
      ),
    },
    {
      key: 'branch_name',
      header: 'Branch',
      render: (r) => <span className="text-xs text-slate-700 whitespace-nowrap">{r.branch_name || '—'}</span>,
    },
    { key: 'phone', header: 'Phone', className: 'text-xs text-slate-600 tabular-nums whitespace-nowrap' },
    {
      key: 'license',
      header: 'License & Expiry',
      render: (r) => (
        <div>
          <div className="font-mono text-[11px] text-slate-800">{r.license_number}</div>
          <div className={`text-[11px] tabular-nums ${r.license_expired ? 'text-rose-700 font-semibold' : r.license_expiring_soon ? 'text-amber-700 font-medium' : 'text-slate-500'}`}>
            Exp: {r.license_expiry_date}{r.license_expired ? ' (Expired)' : r.license_expiring_soon ? ' (Expiring soon)' : ''}
          </div>
        </div>
      ),
    },
    {
      key: 'vehicle',
      header: 'Vehicle',
      render: (r) => (
        <span className="font-mono text-xs text-slate-700 whitespace-nowrap">
          {r.active_assignment?.vehicle_registration || 'Unassigned'}
        </span>
      ),
    },
    { key: 'status', header: 'Status', render: (r) => <StatusBadge status={r.status} /> },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-slate-500">Roster, licensing compliance, and vehicle assignment readiness</p>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
            Driver Management
          </h1>
        </div>
        {canManageResources ? (
          <button
            type="button"
            onClick={openModal}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#0b3b42] hover:bg-[#105059] text-white text-xs font-semibold transition-colors"
          >
            <Plus className="w-4 h-4" />
            Add Driver
          </button>
        ) : null}
      </div>

      <ApiErrorBanner message={errors.drivers} onRetry={refreshDrivers} />

      <DashboardCard hover={false} className="p-0 overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-100">
          <SearchBar value={search} onChange={setSearch} placeholder="Search driver, employee code, or license..." />
        </div>
        {loading.drivers ? (
          <div className="p-5">
            <LoadingSkeleton rows={5} />
          </div>
        ) : (
          <DataTable
            columns={columns}
            data={filtered}
            emptyIcon={Users}
            emptyTitle="No drivers registered yet."
            emptyDescription="Onboard drivers with valid commercial licenses to assign them to vehicles."
          />
        )}
      </DashboardCard>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Onboard Driver" subtitle="Assign branch and record commercial license details.">
        <form onSubmit={handleAdd} className="space-y-4" noValidate>
          <ApiErrorBanner message={apiError} />
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput label="Employee Code" value={form.employee_code} onChange={(e) => setForm({ ...form, employee_code: e.target.value })} error={formErrors.employee_code} />
            <FormInput label="Full Name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} error={formErrors.full_name} />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput label="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} error={formErrors.phone} />
            <FormInput
              label="Branch"
              as="select"
              value={form.branch_id}
              onChange={(e) => setForm({ ...form, branch_id: e.target.value })}
              options={[{ value: '', label: 'Select branch...' }, ...branches.map((b) => ({ value: b.id, label: b.name }))]}
              error={formErrors.branch_id}
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput label="License Number" value={form.license_number} onChange={(e) => setForm({ ...form, license_number: e.target.value })} error={formErrors.license_number} />
            <FormInput label="License Expiry" type="date" value={form.license_expiry_date} onChange={(e) => setForm({ ...form, license_expiry_date: e.target.value })} error={formErrors.license_expiry_date} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100">
              Cancel
            </button>
            <button type="submit" disabled={submitting} className="px-4 py-2 rounded-xl text-xs font-semibold text-white bg-[#0b3b42] hover:bg-[#105059] disabled:opacity-60">
              {submitting ? 'Saving...' : 'Save Driver'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
