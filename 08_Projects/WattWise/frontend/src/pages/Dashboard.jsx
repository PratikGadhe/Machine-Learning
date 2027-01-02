import { Link } from 'react-router'

import { api } from '../api/client.js'
import { ColumnChart, TrendChart } from '../components/charts.jsx'
import DataTable from '../components/DataTable.jsx'
import { Async, Card, Empty, PageHeader, StatCard } from '../components/ui.jsx'
import { formatClockTime, formatInstant, formatNumber, formatWh } from '../format.js'
import { useApi } from '../hooks/useApi.js'

const READINGS_PER_DAY = 144

function Historical({ data }) {
  if (data.readings === 0) {
    return <Empty>No historical readings are loaded. Run load_readings.py.</Empty>
  }
  return (
    <>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <StatCard label="Average per 10 minutes" value={formatWh(data.average_wh)} />
        <StatCard label="Lowest 10 minutes" value={formatWh(data.minimum_wh)} />
        <StatCard label="Highest 10 minutes" value={formatWh(data.maximum_wh)} />
        <StatCard label="Readings" value={formatNumber(data.readings)} />
      </div>
      <p className="mt-2 text-sm text-slate-500">
        {formatClockTime(data.start)} to {formatClockTime(data.end)}
      </p>
    </>
  )
}

export default function Dashboard() {
  const summary = useApi(api.summary)
  const daily = useApi(api.dailyConsumption)
  const profile = useApi(api.hourProfile)
  const recent = useApi((signal) => api.predictions({ limit: 5 }, signal))

  return (
    <>
      <PageHeader title="Dashboard">
        Appliance energy in one low-energy house. Historical dataset figures and your own
        forecasts are shown separately. Nothing here is live consumption.
      </PageHeader>

      <div className="space-y-3">
        <h2 className="text-lg font-semibold">Historical dataset (2016)</h2>
        <Async result={summary}>{(data) => <Historical data={data.historical} />}</Async>
      </div>

      <Card title="Daily appliance energy" note="Historical, in kWh. Days without all 144 readings are left out.">
        <Async result={daily}>
          {(days) => {
            const full = days
              .filter((d) => d.readings === READINGS_PER_DAY)
              .map((d) => ({ day: d.period_start.slice(0, 10), kwh: d.total_wh / 1000 }))
            return full.length ? (
              <TrendChart data={full} x="day" y="kwh" name="kWh" label="Line chart of daily appliance energy in kWh" />
            ) : (
              <Empty>No complete days to show.</Empty>
            )
          }}
        </Async>
      </Card>

      <Card title="Average by hour of day" note="Historical, Wh per 10 minutes.">
        <Async result={profile}>
          {(hours) =>
            hours.length ? (
              <ColumnChart data={hours} x="hour" y="average_wh" name="Average Wh" label="Column chart of average consumption by hour of day" />
            ) : (
              <Empty>No historical readings.</Empty>
            )
          }
        </Async>
      </Card>

      <div className="space-y-3">
        <h2 className="text-lg font-semibold">Your forecasts</h2>
        <Async result={summary}>
          {({ predictions }) => (
            <div className="grid gap-3 sm:grid-cols-3">
              <StatCard label="Forecasts made" value={formatNumber(predictions.total)} />
              <StatCard label="Average forecast" value={formatWh(predictions.average_wh)} />
              <StatCard label="Latest" value={formatInstant(predictions.latest_at)} />
            </div>
          )}
        </Async>
        <Card title="Recent forecasts">
          <Async result={recent}>
            {({ items }) =>
              items.length ? (
                <DataTable
                  caption="Five most recent forecasts"
                  rows={items}
                  rowKey={(p) => p.id}
                  columns={[
                    { header: 'Made', cell: (p) => formatInstant(p.created_at) },
                    { header: 'Forecast for', cell: (p) => formatClockTime(p.target_time) },
                    { header: 'Forecast', numeric: true, cell: (p) => formatWh(p.predicted_wh) },
                  ]}
                />
              ) : (
                <Empty>
                  No forecasts yet. <Link className="text-blue-700 underline" to="/predict">Make one</Link>.
                </Empty>
              )
            }
          </Async>
        </Card>
      </div>
    </>
  )
}
