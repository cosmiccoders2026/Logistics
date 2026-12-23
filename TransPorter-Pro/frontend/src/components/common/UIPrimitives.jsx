import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';

export function DashboardCard({ children, className = '', delay = 0, hover = true }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.32, delay, ease: [0.16, 1, 0.3, 1] }}
      whileHover={hover ? { y: -2, transition: { duration: 0.18 } } : undefined}
      className={`tp-card rounded-2xl p-5 ${className}`}
    >
      {children}
    </motion.div>
  );
}

export function AnimatedNumber({ value, prefix = '', suffix = '', decimals = 0 }) {
  const [display, setDisplay] = useState(0);

  useEffect(() => {
    const target = Number(value) || 0;
    const duration = 520;
    const start = performance.now();
    let frameId;

    const tick = (now) => {
      const progress = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(target * eased);
      if (progress < 1) frameId = requestAnimationFrame(tick);
    };

    frameId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frameId);
  }, [value]);

  const formatted = decimals > 0
    ? display.toFixed(decimals)
    : Math.round(display).toLocaleString('en-IN');

  return (
    <span className="tabular-nums">
      {prefix}
      {formatted}
      {suffix}
    </span>
  );
}

export function StatCard({
  label,
  value,
  prefix = '',
  suffix = '',
  decimals = 0,
  subtitle,
  icon: Icon,
  accent = 'teal',
  delay = 0,
}) {
  const iconTone = {
    teal: 'bg-teal-50 text-teal-800',
    cyan: 'bg-sky-50 text-sky-700',
    mint: 'bg-emerald-50 text-emerald-700',
    lavender: 'bg-violet-50 text-violet-700',
    amber: 'bg-amber-50 text-amber-700',
    rose: 'bg-rose-50 text-rose-700',
  }[accent];

  return (
    <DashboardCard delay={delay} className="flex flex-col justify-between gap-3">
      <div className="flex items-start justify-between gap-3">
        <span className="text-[13px] font-medium text-slate-600">{label}</span>
        {Icon ? (
          <div className={`w-9 h-9 rounded-xl flex items-center justify-center shrink-0 ${iconTone}`}>
            <Icon className="w-[18px] h-[18px]" />
          </div>
        ) : null}
      </div>
      <div>
        <div className="font-display text-2xl sm:text-[28px] font-bold tracking-tight text-slate-900 leading-none">
          <AnimatedNumber value={value} prefix={prefix} suffix={suffix} decimals={decimals} />
        </div>
        {subtitle ? (
          <p className="mt-2 text-xs text-slate-500">{subtitle}</p>
        ) : null}
      </div>
    </DashboardCard>
  );
}

export function StatusBadge({ status }) {
  const key = String(status || '').toLowerCase();
  let tone = 'text-slate-700 bg-slate-100';

  if (['delivered', 'paid', 'available', 'operational', 'active', 'on schedule'].includes(key)) {
    tone = 'text-emerald-800 bg-emerald-50';
  } else if (['in transit', 'on trip', 'ftl'].includes(key)) {
    tone = 'text-teal-800 bg-teal-50';
  } else if (['pending', 'ptl', 'near capacity', 'off duty'].includes(key)) {
    tone = 'text-amber-800 bg-amber-50';
  } else if (['delayed', 'overdue', 'maintenance'].includes(key)) {
    tone = 'text-rose-800 bg-rose-50';
  }

  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-medium whitespace-nowrap ${tone}`}>
      {status}
    </span>
  );
}

export function EmptyState({ icon: Icon, title, description, actionLabel, onAction }) {
  return (
    <div className="py-12 px-6 text-center flex flex-col items-center gap-3">
      {Icon ? (
        <div className="w-11 h-11 rounded-2xl bg-slate-100 text-slate-500 flex items-center justify-center">
          <Icon className="w-5 h-5" />
        </div>
      ) : null}
      <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
      {description ? <p className="text-xs text-slate-500 max-w-sm">{description}</p> : null}
      {actionLabel && onAction ? (
        <button
          type="button"
          onClick={onAction}
          className="mt-1 px-4 py-2 text-xs font-semibold text-white bg-[#0b3b42] hover:bg-[#105059] rounded-xl transition-colors"
        >
          {actionLabel}
        </button>
      ) : null}
    </div>
  );
}

export function LoadingSkeleton({ rows = 4 }) {
  return (
    <div className="space-y-3 animate-pulse">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="h-10 rounded-xl bg-slate-200/70" />
      ))}
    </div>
  );
}

export function ApiErrorBanner({ message, onRetry }) {
  if (!message) return null;
  return (
    <div
      role="alert"
      className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 rounded-xl bg-rose-50 border border-rose-200/80 text-xs text-rose-800"
    >
      <span className="font-medium">{message}</span>
      {onRetry ? (
        <button
          type="button"
          onClick={onRetry}
          className="px-3 py-1 rounded-lg bg-white border border-rose-200 text-rose-800 font-semibold hover:bg-rose-100/60 transition-colors"
        >
          Retry
        </button>
      ) : null}
    </div>
  );
}
