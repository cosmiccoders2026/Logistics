import { useMemo, useState } from 'react';
import { Info, MapPinned, Navigation } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { DEMO_TRACKING_CORRIDORS } from '../../data/mockData';
import { DashboardCard, StatusBadge } from '../../components/common/UIPrimitives';

export default function TrackingPage() {
  const { branchMatches } = useApp();
  const visible = useMemo(
    () => DEMO_TRACKING_CORRIDORS.filter((c) => branchMatches(c.branch)),
    [branchMatches],
  );
  const [activeId, setActiveId] = useState(visible[0]?.tripId || DEMO_TRACKING_CORRIDORS[0].tripId);
  const active = visible.find((c) => c.tripId === activeId) || visible[0] || DEMO_TRACKING_CORRIDORS[0];

  const polylinePoints = active.stops.map((s) => `${s.x},${s.y}`).join(' ');

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-slate-500">
            Demonstration route schematic · Ready for future FastAPI WebSocket + OSRM/Google Maps feed
          </p>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
            Live Tracking
          </h1>
        </div>
        <div className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-amber-50 text-amber-900 border border-amber-200/80 text-xs font-medium">
          <Info className="w-4 h-4 shrink-0" />
          Demonstration Data — Not Live GPS Telemetry
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-4 space-y-3">
          {visible.map((corridor) => (
            <button
              key={corridor.tripId}
              type="button"
              onClick={() => setActiveId(corridor.tripId)}
              className={`w-full text-left tp-card rounded-2xl p-4 transition-all ${
                active.tripId === corridor.tripId
                  ? 'ring-2 ring-[#0b3b42] bg-white'
                  : 'hover:bg-white'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs font-bold text-slate-900">{corridor.tripId}</span>
                <StatusBadge status={corridor.status} />
              </div>
              <p className="mt-1.5 text-sm font-semibold text-slate-800">{corridor.label}</p>
              <p className="mt-1 text-xs text-slate-500">
                {corridor.vehicle} · {corridor.driver}
              </p>
              <p className="mt-2 text-[11px] text-teal-800 font-medium">
                Demo checkpoint: {corridor.lastDemoCheckpoint}
              </p>
            </button>
          ))}
        </div>

        <DashboardCard hover={false} className="xl:col-span-8 flex flex-col gap-4">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="font-display text-base font-bold text-slate-900">{active.label}</h2>
              <p className="text-xs text-slate-500">
                Illustrative corridor schematic ({active.tripId}) · Scheduled ETA {active.eta}
              </p>
            </div>
            <div className="inline-flex items-center gap-1.5 text-xs font-medium text-teal-800">
              <MapPinned className="w-4 h-4" />
              {active.lastDemoCheckpoint}
            </div>
          </div>

          <div className="rounded-2xl bg-gradient-to-br from-[#e8f6f3] via-[#eaf4fb] to-[#f1edfb] border border-slate-200/70 p-4 overflow-hidden">
            <svg viewBox="0 0 640 400" className="w-full h-[320px] sm:h-[360px]">
              <defs>
                <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
                  <path d="M 32 0 L 0 0 0 32" fill="none" stroke="rgba(11,59,66,0.06)" strokeWidth="1" />
                </pattern>
              </defs>
              <rect width="640" height="400" fill="url(#grid)" rx="16" />

              <polyline
                points={polylinePoints}
                fill="none"
                stroke="#0b3b42"
                strokeWidth="4"
                strokeDasharray="10 8"
                strokeLinecap="round"
              />

              {active.stops.map((stop) => (
                <g key={stop.name}>
                  <circle
                    cx={stop.x}
                    cy={stop.y}
                    r="10"
                    fill={stop.reached ? '#0b3b42' : '#ffffff'}
                    stroke="#0b3b42"
                    strokeWidth="3"
                  />
                  <text
                    x={stop.x}
                    y={stop.y + 28}
                    textAnchor="middle"
                    className="fill-slate-800 text-[12px] font-semibold"
                  >
                    {stop.name}
                  </text>
                </g>
              ))}

              <g transform={`translate(${active.truckPos.x}, ${active.truckPos.y})`}>
                <circle r="18" fill="rgba(15,118,110,0.18)" />
                <circle r="11" fill="#0f766e" stroke="#ffffff" strokeWidth="3" />
              </g>
            </svg>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-1">
            {active.stops.map((stop) => (
              <div key={stop.name} className="p-3 rounded-xl bg-slate-50 border border-slate-100 text-xs">
                <div className="flex items-center gap-1.5 font-semibold text-slate-900">
                  <Navigation className="w-3 h-3 text-teal-700" />
                  {stop.name}
                </div>
                <div className="mt-1 text-[11px] text-slate-500">
                  {stop.reached ? 'Demo milestone passed' : 'Upcoming stop'}
                </div>
              </div>
            ))}
          </div>
        </DashboardCard>
      </div>
    </div>
  );
}
