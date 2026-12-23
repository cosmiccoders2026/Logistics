import { EmptyState } from '../common/UIPrimitives';

export function DataTable({
  columns,
  data,
  rowKey = 'id',
  emptyTitle = 'No matching records',
  emptyDescription = 'Try adjusting your search query or selected branch filter.',
  emptyIcon,
}) {
  if (!data || data.length === 0) {
    return (
      <EmptyState
        icon={emptyIcon}
        title={emptyTitle}
        description={emptyDescription}
      />
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left border-collapse">
        <thead>
          <tr className="border-b border-slate-200/80 text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
            {columns.map((col) => (
              <th
                key={col.key}
                className={`py-3 px-4 whitespace-nowrap ${col.align === 'right' ? 'text-right' : ''}`}
              >
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100 text-sm">
          {data.map((row) => (
            <tr key={row[rowKey]} className="hover:bg-teal-50/40 transition-colors">
              {columns.map((col) => (
                <td
                  key={col.key}
                  className={`py-3 px-4 align-middle ${col.align === 'right' ? 'text-right tabular-nums' : ''} ${col.className || ''}`}
                >
                  {col.render ? col.render(row) : row[col.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
