import { useState } from 'react';
import { Network, Plus } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { extractApiErrorMessage } from '../../services/apiClient';
import { transporterApi } from '../../services/transporterApi';
import {
  ApiErrorBanner,
  DashboardCard,
  EmptyState,
  LoadingSkeleton,
  StatusBadge,
} from '../../components/common/UIPrimitives';
import { FormInput } from '../../components/forms/FormControls';
import { Modal } from '../../components/common/Modal';
import { formatVolume, formatWeight } from '../../utils/format';

const HUB_TYPES = [
  { value: 'CROSS_DOCK', label: 'Cross-Dock' },
  { value: 'SORTING_HUB', label: 'Sorting Hub' },
  { value: 'RELAY_DEPOT', label: 'Relay Depot' },
  { value: 'WAREHOUSE', label: 'Warehouse' },
  { value: 'PORT_STAGING', label: 'Port Staging' },
];

export default function HubsPage() {
  const {
    isAuthenticated,
    canManageResources,
    branches,
    hubs,
    loading,
    errors,
    refreshHubs,
    user,
  } = useApp();

  const [modalOpen, setModalOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [apiError, setApiError] = useState(null);
  const [form, setForm] = useState({
    branch_id: '',
    code: '',
    name: '',
    district: '',
    hub_type: 'SORTING_HUB',
    dock_bays: '4',
    storage_weight_kg: '',
    storage_volume_cbm: '',
  });
  const [formErrors, setFormErrors] = useState({});

  const openModal = () => {
    setApiError(null);
    setForm((prev) => ({
      ...prev,
      branch_id: prev.branch_id || user?.branchId || branches[0]?.id || '',
    }));
    setModalOpen(true);
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    setApiError(null);
    const next = {};
    if (!form.branch_id) next.branch_id = 'Select a branch.';
    if (!form.code.trim()) next.code = 'Hub code is required.';
    if (!form.name.trim()) next.name = 'Hub name is required.';
    if (!form.district.trim()) next.district = 'District is required.';
    if (Number(form.storage_weight_kg) <= 0) next.storage_weight_kg = 'Enter a positive weight capacity.';
    if (Number(form.storage_volume_cbm) <= 0) next.storage_volume_cbm = 'Enter a positive volume capacity.';
    setFormErrors(next);
    if (Object.keys(next).length > 0) return;

    setSubmitting(true);
    try {
      await transporterApi.hubs.create({
        branch_id: form.branch_id,
        code: form.code.trim().toUpperCase(),
        name: form.name.trim(),
        district: form.district.trim(),
        hub_type: form.hub_type,
        dock_bays: Number(form.dock_bays) || 4,
        storage_weight_kg: Number(form.storage_weight_kg),
        storage_volume_cbm: Number(form.storage_volume_cbm),
      });
      setForm({
        branch_id: user?.branchId || branches[0]?.id || '',
        code: '',
        name: '',
        district: '',
        hub_type: 'SORTING_HUB',
        dock_bays: '4',
        storage_weight_kg: '',
        storage_volume_cbm: '',
      });
      setModalOpen(false);
      await refreshHubs();
    } catch (err) {
      setApiError(extractApiErrorMessage(err, 'Unable to create hub.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-slate-500">
            Physical district sorting and cross-dock hubs managed separately from organizational branches
          </p>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
            Distribution Hubs
          </h1>
        </div>
        {canManageResources ? (
          <button
            type="button"
            onClick={openModal}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#0b3b42] hover:bg-[#105059] text-white text-xs font-semibold transition-colors"
          >
            <Plus className="w-4 h-4" />
            Add Hub
          </button>
        ) : null}
      </div>

      <ApiErrorBanner message={errors.hubs} onRetry={refreshHubs} />

      {loading.hubs ? (
        <DashboardCard hover={false}>
          <LoadingSkeleton rows={4} />
        </DashboardCard>
      ) : hubs.length === 0 ? (
        <DashboardCard hover={false}>
          <EmptyState
            icon={Network}
            title="No distribution hubs registered yet."
            description={
              isAuthenticated
                ? 'Register transfer hubs linked to your operating branches.'
                : 'Sign in with your account to view and register distribution hubs.'
            }
            actionLabel={canManageResources ? 'Add Hub' : undefined}
            onAction={canManageResources ? openModal : undefined}
          />
        </DashboardCard>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
          {hubs.map((hub, idx) => (
            <DashboardCard key={hub.id} delay={idx * 0.04} className="space-y-4">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-sky-50 text-sky-800 flex items-center justify-center shrink-0">
                    <Network className="w-5 h-5" />
                  </div>
                  <div>
                    <h2 className="font-display text-sm font-bold text-slate-900">{hub.name}</h2>
                    <p className="text-[11px] text-slate-500">
                      {hub.code} · {hub.district}
                    </p>
                  </div>
                </div>
                <StatusBadge status={hub.is_active ? 'Active' : 'Inactive'} />
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs bg-slate-50 rounded-xl p-3">
                <div>
                  <span className="text-slate-500 block">Node Type</span>
                  <span className="font-semibold text-slate-900">{hub.hub_type}</span>
                </div>
                <div>
                  <span className="text-slate-500 block">Parent Branch</span>
                  <span className="font-semibold text-slate-900">{hub.branch_name || '—'}</span>
                </div>
                <div>
                  <span className="text-slate-500 block">Dock Bays</span>
                  <span className="font-semibold text-slate-900 tabular-nums">{hub.dock_bays}</span>
                </div>
                <div>
                  <span className="text-slate-500 block">Weight Capacity</span>
                  <span className="font-semibold text-slate-900 tabular-nums">{formatWeight(hub.storage_weight_kg)}</span>
                </div>
              </div>

              <div className="text-xs text-slate-600 flex justify-between pt-1">
                <span>Volume Capacity</span>
                <span className="font-semibold tabular-nums text-teal-800">{formatVolume(hub.storage_volume_cbm)}</span>
              </div>
            </DashboardCard>
          ))}
        </div>
      )}

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Register Distribution Hub"
        subtitle="Create a physical transfer or sorting hub linked to a branch."
      >
        <form onSubmit={handleCreate} className="space-y-4" noValidate>
          <ApiErrorBanner message={apiError} />
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput
              label="Parent Branch"
              as="select"
              value={form.branch_id}
              onChange={(e) => setForm({ ...form, branch_id: e.target.value })}
              options={[{ value: '', label: 'Select branch...' }, ...branches.map((b) => ({ value: b.id, label: b.name }))]}
              error={formErrors.branch_id}
            />
            <FormInput label="Hub Code" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="e.g. HUB-01" error={formErrors.code} />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput label="Hub Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} error={formErrors.name} />
            <FormInput label="District" value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} error={formErrors.district} />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput label="Hub Type" as="select" value={form.hub_type} onChange={(e) => setForm({ ...form, hub_type: e.target.value })} options={HUB_TYPES} />
            <FormInput label="Dock Bays" type="number" min="1" value={form.dock_bays} onChange={(e) => setForm({ ...form, dock_bays: e.target.value })} />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput label="Storage Weight Capacity (kg)" type="number" value={form.storage_weight_kg} onChange={(e) => setForm({ ...form, storage_weight_kg: e.target.value })} error={formErrors.storage_weight_kg} />
            <FormInput label="Storage Volume Capacity (cbm)" type="number" value={form.storage_volume_cbm} onChange={(e) => setForm({ ...form, storage_volume_cbm: e.target.value })} error={formErrors.storage_volume_cbm} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100">
              Cancel
            </button>
            <button type="submit" disabled={submitting} className="px-4 py-2 rounded-xl text-xs font-semibold text-white bg-[#0b3b42] hover:bg-[#105059] disabled:opacity-60">
              {submitting ? 'Saving...' : 'Save Hub'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
