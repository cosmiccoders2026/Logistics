import { useState } from 'react';
import { Building2, Mail, MapPin, Phone, Plus, Truck, Users } from 'lucide-react';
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
import { formatInr } from '../../utils/format';

export default function BranchesPage() {
  const {
    isAuthenticated,
    isSuperAdmin,
    branches,
    branchPerformance,
    hubs,
    selectedBranchId,
    loading,
    errors,
    refreshBranches,
  } = useApp();

  const [modalOpen, setModalOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [apiError, setApiError] = useState(null);
  const [form, setForm] = useState({
    code: '',
    name: '',
    region: '',
    address: '',
    phone: '',
    email: '',
  });
  const [formErrors, setFormErrors] = useState({});

  const visible =
    selectedBranchId === 'ALL'
      ? branches
      : branches.filter((b) => b.id === selectedBranchId);

  const handleCreate = async (e) => {
    e.preventDefault();
    setApiError(null);
    const next = {};
    if (!form.code.trim()) next.code = 'Branch code is required.';
    if (!form.name.trim()) next.name = 'Branch name is required.';
    if (!form.region.trim()) next.region = 'Region is required.';
    if (!form.address.trim() || form.address.trim().length < 5) {
      next.address = 'Enter a complete branch address.';
    }
    setFormErrors(next);
    if (Object.keys(next).length > 0) return;

    setSubmitting(true);
    try {
      await transporterApi.branches.create({
        code: form.code.trim().toUpperCase(),
        name: form.name.trim(),
        region: form.region.trim(),
        address: form.address.trim(),
        phone: form.phone.trim() || null,
        email: form.email.trim() || null,
      });
      setForm({ code: '', name: '', region: '', address: '', phone: '', email: '' });
      setModalOpen(false);
      await refreshBranches();
    } catch (err) {
      setApiError(extractApiErrorMessage(err, 'Unable to create branch.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-slate-500">
            Organizational branches managed separately from physical district transfer hubs
          </p>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
            Branch Management
          </h1>
        </div>
        {isSuperAdmin ? (
          <button
            type="button"
            onClick={() => {
              setApiError(null);
              setModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#0b3b42] hover:bg-[#105059] text-white text-xs font-semibold transition-colors"
          >
            <Plus className="w-4 h-4" />
            Add Branch
          </button>
        ) : null}
      </div>

      <ApiErrorBanner message={errors.branches} onRetry={refreshBranches} />

      {loading.branches ? (
        <DashboardCard hover={false}>
          <LoadingSkeleton rows={5} />
        </DashboardCard>
      ) : visible.length === 0 ? (
        <DashboardCard hover={false}>
          <EmptyState
            icon={Building2}
            title="No branches configured yet."
            description={
              isAuthenticated
                ? 'Create your first operating branch to begin managing hubs, vehicles, and drivers.'
                : 'Sign in with your account to view and manage operating branches.'
            }
            actionLabel={isSuperAdmin ? 'Add Branch' : undefined}
            onAction={isSuperAdmin ? () => setModalOpen(true) : undefined}
          />
        </DashboardCard>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          {visible.map((branch, idx) => {
            const linkedHubs = hubs.filter((h) => h.branch_id === branch.id);
            const perf = branchPerformance[branch.id];
            const weightUtil = Number(perf?.weight_capacity_utilization_pct || 0);
            const volumeUtil = Number(perf?.volume_capacity_utilization_pct || 0);
            return (
              <DashboardCard key={branch.id} delay={idx * 0.06} className="flex flex-col gap-5">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <div className="w-11 h-11 rounded-2xl bg-[#0b3b42] text-white flex items-center justify-center shrink-0">
                      <Building2 className="w-5 h-5" />
                    </div>
                    <div>
                      <h2 className="font-display text-lg font-bold text-slate-900">{branch.name}</h2>
                      <p className="text-xs text-slate-500">
                        Code {branch.code} · {branch.region}
                      </p>
                    </div>
                  </div>
                  <StatusBadge status={branch.status} />
                </div>

                <div className="space-y-2 text-xs text-slate-600">
                  <div className="flex items-start gap-2">
                    <MapPin className="w-3.5 h-3.5 text-slate-400 shrink-0 mt-0.5" />
                    <span>{branch.address}</span>
                  </div>
                  {branch.phone ? (
                    <div className="flex items-center gap-2">
                      <Phone className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                      <span className="tabular-nums">{branch.phone}</span>
                    </div>
                  ) : null}
                  {branch.email ? (
                    <div className="flex items-center gap-2">
                      <Mail className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                      <span>{branch.email}</span>
                    </div>
                  ) : null}
                </div>

                <div className="grid grid-cols-2 gap-3 pt-4 border-t border-slate-100">
                  <div className="p-3 rounded-xl bg-slate-50">
                    <div className="text-[11px] text-slate-500 flex items-center gap-1">
                      <Truck className="w-3 h-3" /> Fleet
                    </div>
                    <div className="mt-1 font-display text-lg font-bold tabular-nums text-slate-900">
                      {Number(perf?.total_vehicles || 0)}
                    </div>
                  </div>
                  <div className="p-3 rounded-xl bg-slate-50">
                    <div className="text-[11px] text-slate-500 flex items-center gap-1">
                      <Users className="w-3 h-3" /> Active Drivers
                    </div>
                    <div className="mt-1 font-display text-lg font-bold tabular-nums text-slate-900">
                      {Number(perf?.active_drivers || 0)}
                    </div>
                  </div>
                </div>

                <div className="space-y-2.5 text-xs">
                  <div className="flex justify-between">
                    <span className="text-slate-500">Weight capacity utilization</span>
                    <span className="font-semibold tabular-nums text-slate-900">{weightUtil}%</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
                    <div className="h-full rounded-full bg-[#0b3b42]" style={{ width: `${weightUtil}%` }} />
                  </div>
                  <div className="flex justify-between pt-1">
                    <span className="text-slate-500">Volume capacity utilization</span>
                    <span className="font-semibold tabular-nums text-slate-900">{volumeUtil}%</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
                    <div className="h-full rounded-full bg-teal-600" style={{ width: `${volumeUtil}%` }} />
                  </div>
                </div>

                <div className="pt-4 border-t border-slate-100 flex items-center justify-between text-xs">
                  <span className="text-slate-500">{linkedHubs.length} linked district hub(s)</span>
                  <span className="font-semibold text-slate-900 tabular-nums">
                    {formatInr(perf?.total_invoiced_revenue || 0)}
                  </span>
                </div>
              </DashboardCard>
            );
          })}
        </div>
      )}

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Add Operating Branch"
        subtitle="Create a branch organization record in the backend database."
      >
        <form onSubmit={handleCreate} className="space-y-4" noValidate>
          <ApiErrorBanner message={apiError} />
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput label="Branch Code" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="e.g. BR-01" error={formErrors.code} />
            <FormInput label="Branch Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} error={formErrors.name} />
          </div>
          <FormInput label="Region" value={form.region} onChange={(e) => setForm({ ...form, region: e.target.value })} error={formErrors.region} />
          <FormInput label="Address" as="textarea" value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} error={formErrors.address} />
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput label="Phone (optional)" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
            <FormInput label="Email (optional)" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100">
              Cancel
            </button>
            <button type="submit" disabled={submitting} className="px-4 py-2 rounded-xl text-xs font-semibold text-white bg-[#0b3b42] hover:bg-[#105059] disabled:opacity-60">
              {submitting ? 'Saving...' : 'Save Branch'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
