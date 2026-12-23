import { Search } from 'lucide-react';

export function SearchBar({ value, onChange, placeholder = 'Search...', className = '' }) {
  return (
    <div className={`relative w-full sm:w-72 ${className}`}>
      <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="w-full pl-9 pr-3 py-2 text-sm bg-white border border-slate-200/90 rounded-xl text-slate-800 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-teal-700/20 focus:border-teal-700 transition-colors"
      />
    </div>
  );
}

export function FormInput({
  label,
  error,
  as = 'input',
  options = [],
  className = '',
  ...props
}) {
  const baseClass = `w-full px-3.5 py-2.5 text-sm bg-slate-50/70 border rounded-xl text-slate-900 placeholder:text-slate-400 focus:outline-none focus:bg-white focus:ring-2 focus:ring-teal-700/20 transition-colors ${
    error ? 'border-rose-400 focus:border-rose-500' : 'border-slate-200 focus:border-teal-700'
  } ${className}`;

  return (
    <label className="block space-y-1.5">
      {label ? <span className="text-xs font-semibold text-slate-700">{label}</span> : null}
      {as === 'select' ? (
        <select className={baseClass} {...props}>
          {options.map((opt) => (
            <option key={typeof opt === 'string' ? opt : opt.value} value={typeof opt === 'string' ? opt : opt.value}>
              {typeof opt === 'string' ? opt : opt.label}
            </option>
          ))}
        </select>
      ) : as === 'textarea' ? (
        <textarea className={baseClass} rows={3} {...props} />
      ) : (
        <input className={baseClass} {...props} />
      )}
      {error ? <span className="block text-xs text-rose-600">{error}</span> : null}
    </label>
  );
}
