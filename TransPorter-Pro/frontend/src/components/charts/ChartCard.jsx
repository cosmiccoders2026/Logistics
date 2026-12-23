import { DashboardCard } from '../common/UIPrimitives';

export function ChartCard({ title, subtitle, action, children, className = '', delay = 0 }) {
  return (
    <DashboardCard delay={delay} hover={false} className={`flex flex-col gap-4 ${className}`}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="font-display text-[15px] font-bold text-slate-900">{title}</h3>
          {subtitle ? <p className="mt-0.5 text-xs text-slate-500">{subtitle}</p> : null}
        </div>
        {action ? <div className="shrink-0">{action}</div> : null}
      </div>
      <div className="w-full min-h-[240px] flex-1">{children}</div>
    </DashboardCard>
  );
}
