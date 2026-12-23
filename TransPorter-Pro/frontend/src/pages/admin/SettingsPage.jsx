import { useState } from 'react';
import { Check } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { DashboardCard } from '../../components/common/UIPrimitives';
import { FormInput } from '../../components/forms/FormControls';

export default function SettingsPage() {
  const { user, branches, selectedBranchId, setSelectedBranch, isAuthenticated } = useApp();
  const [routingProvider, setRoutingProvider] = useState('OSRM (OpenStreetMap)');
  const [saved, setSaved] = useState(false);

  const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || '/api/v1';

  const handleSave = (e) => {
    e.preventDefault();
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <p className="text-xs font-medium text-slate-500">Account profile, branch filter, and environment integration settings</p>
        <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
          Settings
        </h1>
      </div>

      <form onSubmit={handleSave} className="space-y-5">
        <DashboardCard hover={false} className="space-y-4">
          <h2 className="font-display text-sm font-bold text-slate-900">Workspace Profile</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormInput label="Full Name" value={user?.name || ''} readOnly placeholder="Not signed in" />
            <FormInput label="Email" type="email" value={user?.email || ''} readOnly placeholder="Not signed in" />
          </div>
          <FormInput
            label="Default Branch Filter"
            as="select"
            value={selectedBranchId}
            onChange={(e) => setSelectedBranch(e.target.value)}
            disabled={!isAuthenticated || branches.length === 0}
            options={[
              { value: 'ALL', label: 'All Branches' },
              ...branches.map((b) => ({ value: b.id, label: b.name })),
            ]}
          />
        </DashboardCard>

        <DashboardCard hover={false} className="space-y-4">
          <h2 className="font-display text-sm font-bold text-slate-900">Backend & Routing Integration</h2>
          <p className="text-xs text-slate-500">
            API base URL is configured through environment variables. Secrets and API keys stay strictly on the server.
          </p>
          <FormInput
            label="FastAPI Base URL"
            value={apiBaseUrl}
            readOnly
          />
          <FormInput
            label="Routing Provider Adapter"
            as="select"
            value={routingProvider}
            onChange={(e) => setRoutingProvider(e.target.value)}
            options={['OSRM (OpenStreetMap)', 'Google Maps Platform']}
          />
        </DashboardCard>

        <div className="flex items-center gap-3">
          <button
            type="submit"
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#0b3b42] hover:bg-[#105059] text-white text-xs font-semibold transition-colors"
          >
            {saved ? (
              <>
                <Check className="w-4 h-4" />
                Preferences Saved
              </>
            ) : (
              'Save Preferences'
            )}
          </button>
          {saved ? <span className="text-xs text-emerald-700">Saved for this session.</span> : null}
        </div>
      </form>
    </div>
  );
}
