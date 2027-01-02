import { api } from '../api/client.js'
import { MetricChart } from '../components/charts.jsx'
import DataTable from '../components/DataTable.jsx'
import { Async, Card, PageHeader } from '../components/ui.jsx'
import { formatClockTime, formatNumber } from '../format.js'
import { useApi } from '../hooks/useApi.js'

const METRICS = [
  ['mae', 'MAE (Wh)', 'Typical miss. Lower is better.'],
  ['rmse', 'RMSE (Wh)', 'Punishes large misses. Lower is better.'],
  ['mse', 'MSE (Wh²)', 'RMSE squared. Lower is better.'],
  ['r2', 'R²', 'Variation explained. Higher is better; below 0 is worse than the average.'],
]

const threeDecimals = (v) => v.toFixed(3)

function Results({ data }) {
  const rows = [
    ...data.models,
    ...data.baselines.map((b) => ({ ...b, name: `Baseline: ${b.name}`, baseline: true })),
  ]
  const columns = [
    {
      header: 'Model',
      cell: (r) => (
        <>
          {r.name}
          {r.is_selected && (
            <span className="ml-2 rounded-full bg-blue-100 px-2 py-0.5 text-xs font-medium text-blue-800">
              Selected
            </span>
          )}
        </>
      ),
    },
  ]
  const table = (period) => [
    ...columns,
    { header: 'MAE', numeric: true, cell: (r) => formatNumber(r[period].mae) },
    { header: 'MSE', numeric: true, cell: (r) => formatNumber(r[period].mse) },
    { header: 'RMSE', numeric: true, cell: (r) => formatNumber(r[period].rmse) },
    { header: 'R²', numeric: true, cell: (r) => threeDecimals(r[period].r2) },
  ]
  const common = {
    rows,
    rowKey: (r) => r.name,
    rowClass: (r) => (r.is_selected ? 'bg-blue-50' : r.baseline ? 'text-slate-500' : ''),
  }
  const { training } = data

  return (
    <>
      <Card title="Validation results" note="Averaged over five time-ordered folds. The model was selected from these.">
        <DataTable
          caption="Validation metrics"
          columns={[
            ...table('validation'),
            { header: 'Fit time (s)', numeric: true, cell: (r) => (r.fit_seconds == null ? '–' : r.fit_seconds < 0.01 ? '<0.01' : r.fit_seconds.toFixed(2)) },
          ]}
          {...common}
        />
      </Card>
      <Card
        title="Test results"
        note={`Scored after the choice was made, on ${formatClockTime(training.test_start)} to ${formatClockTime(training.test_end)}. They did not influence the selection.`}
      >
        <DataTable caption="Test metrics" columns={table('test')} {...common} />
      </Card>
      {METRICS.map(([key, title, note]) => (
        <Card key={key} title={title} note={note}>
          <MetricChart
            label={`Bar chart comparing ${title} for each model. Values are in the tables above.`}
            data={rows.map((r) => ({
              name: r.is_selected ? `${r.name} ★` : r.name.replace('Support Vector Regression', 'SVR'),
              validation: r.validation[key],
              test: r.test[key],
            }))}
          />
        </Card>
      ))}
      <p className="text-sm text-slate-500">★ Selected model.</p>
    </>
  )
}

export default function Compare() {
  const comparison = useApi(api.comparison)
  return (
    <>
      <PageHeader title="Model comparison">
        Nine regression algorithms and two simple baselines, from the latest registered training
        run. Opening this page does not train anything.
      </PageHeader>
      <Async result={comparison}>{(data) => <Results data={data} />}</Async>
    </>
  )
}
