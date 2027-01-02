export function PageHeader({ title, children }) {
  return (
    <div>
      <h1 className="text-2xl font-semibold">{title}</h1>
      {children && <p className="mt-1 text-sm text-slate-600">{children}</p>}
    </div>
  )
}

export function Card({ title, note, children }) {
  return (
    <section className="rounded-lg border border-slate-200 bg-white p-4 md:p-5">
      {title && <h2 className="font-semibold">{title}</h2>}
      {note && <p className="mt-0.5 text-sm text-slate-500">{note}</p>}
      <div className={title ? 'mt-4' : ''}>{children}</div>
    </section>
  )
}

export function StatCard({ label, value }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <p className="text-sm text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold">{value}</p>
    </div>
  )
}

export function Loading() {
  return (
    <p role="status" className="py-6 text-center text-sm text-slate-500">
      Loading…
    </p>
  )
}

export function ErrorMessage({ error, onRetry }) {
  return (
    <div role="alert" className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">
      <p>{error.message}</p>
      {error.details?.length > 0 && (
        <ul className="mt-1 list-disc pl-5">
          {error.details.map((d) => (
            <li key={d.field + d.message}>
              {d.field.replace('body.', '')}: {d.message}
            </li>
          ))}
        </ul>
      )}
      {onRetry && (
        <button type="button" className="button-secondary mt-2" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  )
}

export function Empty({ children }) {
  return <p className="py-6 text-center text-sm text-slate-500">{children}</p>
}

/** Render the result of useApi, with its loading and error states. */
export function Async({ result, children }) {
  if (result.loading) return <Loading />
  if (result.error) return <ErrorMessage error={result.error} onRetry={result.reload} />
  return children(result.data)
}
