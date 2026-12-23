import { Building2, Mail, MapPin, Phone, Truck, Users } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { DashboardCard, StatusBadge } from '../../components/common/UIPrimitives';
import { formatInr } from '../../utils/format';

export default function BranchesPage() {
  const { branches, branchMatches, hubs } = useApp();
  const visible = branches.filter((b) => branchMatches(b.name));

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-medium text-slate-500">
          Organizational Branches · Separate from physical district transfer hubs
        </p>
        <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
          Branch Management
        </h1>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {visible.map((branch, idx) => {
          const linkedHubs = hubs.filter((h) => h.parentBranch === branch.name);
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
                <div className="flex items-center gap-2">
                  <Phone className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                  <span className="tabular-nums">{branch.phone}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Mail className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                  <span>{branch.email}</span>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3 pt-4 border-t border-slate-100">
                <div className="p-3 rounded-xl bg-slate-50">
                  <div className="text-[11px] text-slate-500 flex items-center gap-1">
                    <Truck className="w-3 h-3" /> Fleet
                  </div>
                  <div className="mt-1 font-display text-lg font-bold tabular-nums text-slate-900">
                    {branch.vehicleCount}
                  </div>
                </div>
                <div className="p-3 rounded-xl bg-slate-50">
                  <div className="text-[11px] text-slate-500 flex items-center gap-1">
                    <Users className="w-3 h-3" /> Active Drivers
                  </div>
                  <div className="mt-1 font-display text-lg font-bold tabular-nums text-slate-900">
                    {branch.activeDrivers}
                  </div>
                </div>
              </div>

              <div className="space-y-2.5 text-xs">
                <div className="flex justify-between">
                  <span className="text-slate-500">Capacity utilization (wt/vol)</span>
                  <span className="font-semibold tabular-nums text-slate-900">{branch.capacityUtilization}%</span>
                </div>
                <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
                  <div className="h-full rounded-full bg-[#0b3b42]" style={{ width: `${branch.capacityUtilization}%` }} />
                </div>
                <div className="flex justify-between pt-1">
                  <span className="text-slate-500">Time utilization (active hours)</span>
                  <span className="font-semibold tabular-nums text-slate-900">{branch.timeUtilization}%</span>
                </div>
                <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
                  <div className="h-full rounded-full bg-violet-500" style={{ width: `${branch.timeUtilization}%` }} />
                </div>
              </div>

              <div className="pt-4 border-t border-slate-100 flex items-center justify-between text-xs">
                <span className="text-slate-500">{linkedHubs.length} linked district hub(s)</span>
                <span className="font-semibold text-slate-900 tabular-nums">
                  {formatInr(branch.monthlyRevenue)} / mo
                </span>
              </div>
            </DashboardCard>
          );
        })}
      </div>
    </div>
  );
}
