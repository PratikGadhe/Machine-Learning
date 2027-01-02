import { useState } from 'react'

import { api } from '../api/client.js'
import { Async, Card, ErrorMessage, PageHeader } from '../components/ui.jsx'
import { currentInterval, formatClockTime, formatWh } from '../format.js'
import { useApi } from '../hooks/useApi.js'

const ago = (i) => `${(i + 1) * 10} minutes before`

function Result({ result, actual }) {
  return (
    <Card title="Forecast">
      <p className="text-4xl font-semibold">{formatWh(result.predicted_wh)}</p>
      <p className="mt-1 text-sm text-slate-600">
        Appliance energy for the 10 minutes starting {formatClockTime(result.target_time)}
      </p>
      {actual != null && (
        <p className="mt-3 text-sm">
          Measured at that time: <strong>{formatWh(actual)}</strong> (difference{' '}
          {formatWh(Math.abs(result.predicted_wh - actual))})
        </p>
      )}
      {result.warnings.map((w) => (
        <p key={w} className="mt-3 rounded-md bg-amber-50 p-2 text-sm text-amber-900">
          Warning: {w}
        </p>
      ))}
      <p className="mt-3 text-xs text-slate-500">
        {result.model.name}, version {result.model.version}. Saved to history.
      </p>
    </Card>
  )
}

function Form({ rules, range }) {
  const [readings, setReadings] = useState(() => Array(rules.readings).fill(''))
  const [targetTime, setTargetTime] = useState(currentInterval)
  const [historyTime, setHistoryTime] = useState('2016-05-10T18:00')
  // Set while the form still holds exactly what was loaded from history.
  const [loaded, setLoaded] = useState(null)
  const [outcome, setOutcome] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  // Any edit makes the shown forecast and the loaded actual value out of date.
  function changed() {
    setLoaded(null)
    setOutcome(null)
    setError(null)
  }

  async function run(action) {
    setBusy(true)
    setError(null)
    try {
      await action()
    } catch (e) {
      setError(e)
    } finally {
      setBusy(false)
    }
  }

  const loadHistory = () =>
    run(async () => {
      changed()
      const past = await api.readingWindow(`${historyTime}:00`)
      setReadings(past.readings.map(String))
      setTargetTime(past.target_time.slice(0, 16))
      setLoaded({ actual: past.actual_wh })
    })

  const submit = (event) => {
    event.preventDefault()
    run(async () => {
      setOutcome(null)
      const result = await api.createPrediction({
        readings: readings.map(Number),
        target_time: `${targetTime}:00`,
        source: loaded ? 'history' : 'manual',
      })
      setOutcome({ result, actual: loaded?.actual })
    })
  }

  return (
    <>
      <Card title="Load from history" note="Fill the form from a moment in the 2016 dataset and compare with what was measured.">
        <fieldset disabled={busy} className="flex flex-wrap items-end gap-3">
          <label className="text-sm">
            <span className="mb-1 block font-medium">Moment in the dataset</span>
            <input
              type="datetime-local"
              className="input"
              step="600"
              min={range.start?.slice(0, 16)}
              max={range.end?.slice(0, 16)}
              value={historyTime}
              onChange={(e) => setHistoryTime(e.target.value)}
            />
          </label>
          <button type="button" className="button-secondary" onClick={loadHistory} disabled={!historyTime}>
            Load readings
          </button>
        </fieldset>
      </Card>

      <Card title="Readings" note={`Appliance energy in ${rules.unit} for each of the previous ${rules.readings} ten-minute intervals.`}>
        <form onSubmit={submit}>
          {/* Locked while a request runs, so a result always matches the inputs. */}
          <fieldset disabled={busy} className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-3">
              {readings.map((value, i) => (
                <label key={i} className="text-sm">
                  <span className="mb-1 block font-medium">{ago(i)}</span>
                  <input
                    type="number"
                    className="input"
                    required
                    min={rules.minimum_wh}
                    max={rules.maximum_wh}
                    step="any"
                    value={value}
                    onChange={(e) => {
                      setReadings(readings.map((r, j) => (j === i ? e.target.value : r)))
                      changed()
                    }}
                  />
                </label>
              ))}
            </div>
            <label className="block text-sm sm:w-64">
              <span className="mb-1 block font-medium">Forecast for</span>
              <input
                type="datetime-local"
                className="input"
                required
                step="600"
                value={targetTime}
                onChange={(e) => {
                  setTargetTime(e.target.value)
                  changed()
                }}
              />
            </label>
            <button type="submit" className="button">
              {busy ? 'Working…' : 'Forecast'}
            </button>
          </fieldset>
        </form>
      </Card>

      <div aria-live="polite" className="space-y-4">
        {error && <ErrorMessage error={error} />}
        {outcome && <Result {...outcome} />}
      </div>
    </>
  )
}

export default function Predict() {
  const setup = useApi((signal) =>
    Promise.all([api.selectedModel(signal), api.summary(signal)]),
  )
  return (
    <>
      <PageHeader title="Predict">
        Forecast appliance energy for a 10-minute interval from the hour before it.
      </PageHeader>
      <Async result={setup}>
        {([selected, summary]) => (
          <Form rules={selected.input_rules} range={summary.historical} />
        )}
      </Async>
    </>
  )
}
