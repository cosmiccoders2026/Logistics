import { useMemo, useState } from 'react';
import { Plus } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { DashboardCard, StatusBadge } from '../../components/common/UIPrimitives';
import { Modal } from '../../components/common/Modal';
import { FormInput } from '../../components/forms/FormControls';
import { calcPct, formatVolume, formatWeight } from '../../utils/format';

export default function TripsPage() {
  const { trips, setTrips, vehicles, drivers, shipments, branchMatches } = useApp();
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({
    branch: 'Chennai',
    route: '',
    vehicle: vehicles[0]?.regNumber || '',
    driver: drivers[0]?.name || '',
    selectedIds: [],
  });
  const [error, setError] = useState('');

  const scopedTrips = useMemo(
    () => trips.filter((t) => branchMatches(t.branch)),
    [trips, branchMatches],
  );

  const toggleShipment = (id) => {
    setForm((prev) => ({
      ...prev,
      selectedIds: prev.selectedIds.includes(id)
        ? prev.selectedIds.filter((item) => item !== id)
        : [...prev.selectedIds, id],
    }));
  };

  const handleCreate = (e) => {
    e.preventDefault();
    if (!form.route.trim()) {
      setError('Enter the trip corridor route.');
      return;
    }
    if (form.selectedIds.length === 0) {
      setError('Select at least one shipment for this trip manifest.');
      return;
    }
    const chosenVeh = vehicles.find((v) => v.regNumber === form.vehicle) || vehicles[0];
    const picked = shipments.filter((s) => form.selectedIds.includes(s.id));
    const loadedW = picked.reduce((acc, s) => acc + s.weightKg, 0);
    const loadedV = picked.reduce((acc, s) => acc + s.volumeCbm, 0);

    setTrips((prev) => [
      {
        id: `TRP-${Math.floor(910 + Math.random() * 80)}`,
        branch: form.branch,
        route: form.route.trim(),
        vehicle: form.vehicle,
        driver: form.driver,
        shipmentIds: form.selectedIds,
        maxWeightKg: chosenVeh?.maxWeightKg || 12000,
        loadedWeightKg: loadedW,
        maxVolumeCbm: chosenVeh?.maxVolumeCbm || 46,
        loadedVolumeCbm: loadedV,
        timeUtilizationPct: 0,
        departure: '2026-12-23 07:00',
        eta: '2026-12-23 19:30',
        distanceKm: 320,
        progressPct: 0,
        status: 'Pending',
      },
      ...prev,
    ]);
    setError('');
    setForm({ branch: 'Chennai', route: '', vehicle: vehicles[0]?.regNumber || '', driver: drivers[0]?.name || '', selectedIds: [] });
    setModalOpen(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-slate-500">Multi-shipment dispatch with separate weight, volume, and time utilization</p>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
            Trip & Dispatch Management
          </h1>
        </div>
        <button
          type="button"
          onClick={() => setModalOpen(true)}
          className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#0b3b42] hover:bg-[#105059] text-white text-xs font-semibold transition-colors"
        >
          <Plus className="w-4 h-4" />
          Assemble Trip
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {scopedTrips.map((trip, idx) => {
          const wPct = calcPct(trip.loadedWeightKg, trip.maxWeightKg);
          const vPct = calcPct(trip.loadedVolumeCbm, trip.maxVolumeCbm);
          return (
            <DashboardCard key={trip.id} delay={idx * 0.05} className="space-y-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-bold text-slate-900">{trip.id}</span>
                    <span className="text-xs text-slate-400">·</span>
                    <span className="text-xs text-slate-600">{trip.branch}</span>
                  </div>
                  <p className="mt-1 text-sm font-medium text-slate-800">{trip.route}</p>
                </div>
                <StatusBadge status={trip.status} />
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs bg-slate-50/90 rounded-xl p-3">
                <div>
                  <span className="text-slate-500 block">Vehicle</span>
                  <span className="font-mono font-semibold text-slate-900">{trip.vehicle}</span>
                </div>
                <div>
                  <span className="text-slate-500 block">Driver</span>
                  <span className="font-semibold text-slate-900">{trip.driver}</span>
                </div>
                <div>
                  <span className="text-slate-500 block">ETA</span>
                  <span className="font-medium text-slate-800 tabular-nums">{trip.eta}</span>
                </div>
              </div>

              <div className="space-y-2.5 text-xs">
                <div>
                  <div className="flex justify-between mb-1">
                    <span className="text-slate-600">Weight Load ({formatWeight(trip.loadedWeightKg)} / {formatWeight(trip.maxWeightKg)})</span>
                    <span className="font-semibold tabular-nums text-[#0b3b42]">{wPct}%</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
                    <div className="h-full rounded-full bg-[#0b3b42]" style={{ width: `${wPct}%` }} />
                  </div>
                </div>
                <div>
                  <div className="flex justify-between mb-1">
                    <span className="text-slate-600">Volume Load ({formatVolume(trip.loadedVolumeCbm)} / {formatVolume(trip.maxVolumeCbm)})</span>
                    <span className="font-semibold tabular-nums text-teal-700">{vPct}%</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
                    <div className="h-full rounded-full bg-teal-600" style={{ width: `${vPct}%` }} />
                  </div>
                </div>
                <div className="flex items-center justify-between pt-1">
                  <span className="text-slate-500">Time utilization (scheduled hours)</span>
                  <span className="font-semibold tabular-nums text-violet-700">{trip.timeUtilizationPct}%</span>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-xs">
                <span className="text-slate-600">
                  Shipments ({trip.shipmentIds.length}):{' '}
                  <span className="font-mono text-slate-800">{trip.shipmentIds.join(', ')}</span>
                </span>
                <span className="text-slate-500 tabular-nums">{trip.distanceKm} km</span>
              </div>
            </DashboardCard>
          );
        })}
      </div>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Assemble Multi-Shipment Trip" subtitle="Consolidate one or more shipments onto a vehicle manifest." width="max-w-xl">
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput label="Branch" as="select" value={form.branch} onChange={(e) => setForm({ ...form, branch: e.target.value })} options={['Chennai', 'Madurai', 'Coimbatore']} />
            <FormInput label="Corridor Route" value={form.route} onChange={(e) => setForm({ ...form, route: e.target.value })} placeholder="Chennai -> Salem -> Coimbatore" />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput label="Vehicle" as="select" value={form.vehicle} onChange={(e) => setForm({ ...form, vehicle: e.target.value })} options={vehicles.map((v) => ({ value: v.regNumber, label: `${v.regNumber} (${formatWeight(v.maxWeightKg)} / ${v.maxVolumeCbm} cbm)` }))} />
            <FormInput label="Driver" as="select" value={form.driver} onChange={(e) => setForm({ ...form, driver: e.target.value })} options={drivers.map((d) => d.name)} />
          </div>
          <div className="space-y-2">
            <span className="text-xs font-semibold text-slate-700">Select Shipments for Manifest</span>
            <div className="max-h-44 overflow-y-auto border border-slate-200 rounded-xl divide-y divide-slate-100">
              {shipments.map((s) => (
                <label key={s.id} className="flex items-center justify-between gap-3 px-3 py-2.5 text-xs hover:bg-slate-50 cursor-pointer">
                  <div className="flex items-center gap-2.5">
                    <input
                      type="checkbox"
                      checked={form.selectedIds.includes(s.id)}
                      onChange={() => toggleShipment(s.id)}
                      className="rounded border-slate-300 text-teal-800"
                    />
                    <span className="font-mono font-semibold text-slate-900">{s.id}</span>
                    <span className="text-slate-600">{s.origin} → {s.destination}</span>
                  </div>
                  <span className="text-slate-500 tabular-nums">{formatWeight(s.weightKg)} / {s.volumeCbm} cbm</span>
                </label>
              ))}
            </div>
          </div>
          {error ? <p className="text-xs text-rose-600">{error}</p> : null}
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100">Cancel</button>
            <button type="submit" className="px-4 py-2 rounded-xl text-xs font-semibold text-white bg-[#0b3b42] hover:bg-[#105059]">Create Trip</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
