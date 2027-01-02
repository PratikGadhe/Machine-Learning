/** columns: [{ header, cell(row), numeric? }] */
export default function DataTable({ caption, columns, rows, rowKey, rowClass }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-b border-slate-200 text-slate-500">
            {columns.map((c) => (
              <th key={c.header} scope="col" className={`px-2 py-2 font-medium whitespace-nowrap ${c.numeric ? 'text-right' : 'text-left'}`}>
                {c.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={rowKey(row)} className={`border-b border-slate-100 ${rowClass?.(row) ?? ''}`}>
              {columns.map((c) => (
                <td key={c.header} className={`px-2 py-2 whitespace-nowrap ${c.numeric ? 'text-right tabular-nums' : ''}`}>
                  {c.cell(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
