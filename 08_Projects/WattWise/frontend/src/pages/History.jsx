import { useEffect, useRef, useState } from 'react'

import { api } from '../api/client.js'
import DataTable from '../components/DataTable.jsx'
import { Async, Card, Empty, PageHeader } from '../components/ui.jsx'
import { formatClockTime, formatInstant, formatWh } from '../format.js'
import { useApi } from '../hooks/useApi.js'

export const PAGE_SIZE = 10

/** Turn a date input into the start or end of that day in the viewer's zone. */
function dayBoundary(date, time) {
  const value = new Date(`${date}T${time}`)
  // A date input accepts six-digit years, which this cannot parse.
  return date && !Number.isNaN(value.getTime()) ? value.toISOString() : ''
}

function Detail({ id, onClose }) {
  const result = useApi((signal) => api.prediction(id, signal), id)
  const dialog = useRef(null)

  useEffect(() => {
    const element = dialog.current
    // showModal traps focus and closes on Escape. jsdom does not implement it.
    if (element.showModal) element.showModal()
    else element.setAttribute('open', '')
  }, [])

  return (
    <dialog
      ref={dialog}
      onClose={onClose}
      aria-label={`Forecast ${id}`}
      className="m-0 ml-auto h-dvh max-h-dvh w-full max-w-md overflow-y-auto border-l border-slate-200 bg-white p-5 backdrop:bg-slate-900/30"
    >
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">Forecast {id}</h2>
        <button type="button" className="button-secondary" onClick={onClose}>
          Close
        </button>
      </div>
      <Async result={result}>
        {(p) => (
          <dl className="mt-4 space-y-3 text-sm">
            {[
              ['Forecast', formatWh(p.predicted_wh)],
              ['Forecast for', formatClockTime(p.target_time)],
              ['Made', formatInstant(p.created_at)],
              ['Input source', p.source === 'history' ? 'Loaded from history' : 'Typed in'],
              ['Model', p.model.name],
              ['Model version', p.model.version],
            ].map(([term, value]) => (
              <div key={term}>
                <dt className="text-slate-500">{term}</dt>
                <dd className="font-medium">{value}</dd>
              </div>
            ))}
            <div>
              <dt className="text-slate-500">Readings used</dt>
              <dd>
                <ul>
                  {p.readings.map((r, i) => (
                    <li key={i}>
                      {(i + 1) * 10} minutes before: <strong>{formatWh(r)}</strong>
                    </li>
                  ))}
                </ul>
              </dd>
            </div>
            {p.warnings.map((w) => (
              <div key={w} className="rounded-md bg-amber-50 p-2 text-amber-900">
                Warning: {w}
              </div>
            ))}
          </dl>
        )}
      </Async>
    </dialog>
  )
}

export default function History() {
  const [filters, setFilters] = useState({ model_id: '', from: '', to: '' })
  const [page, setPage] = useState(0)
  const [openId, setOpenId] = useState(null)

  const params = {
    model_id: filters.model_id,
    created_from: dayBoundary(filters.from, '00:00:00'),
    created_to: dayBoundary(filters.to, '23:59:59.999'),
    limit: PAGE_SIZE,
    offset: page * PAGE_SIZE,
  }
  const predictions = useApi((signal) => api.predictions(params, signal), JSON.stringify(params))
  const models = useApi(api.models)

  const filter = (name) => (event) => {
    setFilters({ ...filters, [name]: event.target.value })
    setPage(0)
  }
  const filtered = Object.values(filters).some(Boolean)

  return (
    <>
      <PageHeader title="History">Every forecast made with this application.</PageHeader>

      <Card>
        <div className="flex flex-wrap items-end gap-3">
          <label className="text-sm">
            <span className="mb-1 block font-medium">Model</span>
            <select className="input" value={filters.model_id} onChange={filter('model_id')}>
              <option value="">All models</option>
              {models.data?.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name} ({m.version})
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm">
            <span className="mb-1 block font-medium">Made from</span>
            <input type="date" className="input" value={filters.from} onChange={filter('from')} />
          </label>
          <label className="text-sm">
            <span className="mb-1 block font-medium">Made until</span>
            <input type="date" className="input" value={filters.to} onChange={filter('to')} />
          </label>
        </div>
      </Card>

      <Card>
        <Async result={predictions}>
          {({ items, total }) =>
            total === 0 ? (
              <Empty>{filtered ? 'No forecasts match these filters.' : 'No forecasts yet.'}</Empty>
            ) : (
              <>
                <DataTable
                  caption="Forecasts, newest first"
                  rows={items}
                  rowKey={(p) => p.id}
                  columns={[
                    { header: 'Made', cell: (p) => formatInstant(p.created_at) },
                    { header: 'Forecast for', cell: (p) => formatClockTime(p.target_time) },
                    { header: 'Forecast', numeric: true, cell: (p) => formatWh(p.predicted_wh) },
                    { header: 'Model', cell: (p) => p.model.name },
                    {
                      header: 'Details',
                      cell: (p) => (
                        <button type="button" className="text-blue-700 underline" aria-label={`View forecast ${p.id}`} onClick={() => setOpenId(p.id)}>
                          View
                        </button>
                      ),
                    },
                  ]}
                />
                <div className="mt-4 flex items-center justify-between text-sm">
                  <span>
                    {page * PAGE_SIZE + 1}–{page * PAGE_SIZE + items.length} of {total}
                  </span>
                  <span className="flex gap-2">
                    <button type="button" className="button-secondary" disabled={page === 0} onClick={() => setPage(page - 1)}>
                      Previous
                    </button>
                    <button type="button" className="button-secondary" disabled={(page + 1) * PAGE_SIZE >= total} onClick={() => setPage(page + 1)}>
                      Next
                    </button>
                  </span>
                </div>
              </>
            )
          }
        </Async>
      </Card>

      {openId !== null && <Detail id={openId} onClose={() => setOpenId(null)} />}
    </>
  )
}
