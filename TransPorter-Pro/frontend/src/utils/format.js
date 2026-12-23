export function formatInr(amount) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(Number(amount || 0));
}

export function formatWeight(kg) {
  const num = Number(kg || 0);
  if (num >= 1000) {
    return `${(num / 1000).toFixed(1)} t`;
  }
  return `${num.toLocaleString('en-IN')} kg`;
}

export function formatVolume(cbm) {
  return `${Number(cbm || 0).toLocaleString('en-IN')} cbm`;
}

export function calcPct(used, max) {
  if (!max || max <= 0) return 0;
  return Math.min(100, Math.round((Number(used) / Number(max)) * 1000) / 10);
}
