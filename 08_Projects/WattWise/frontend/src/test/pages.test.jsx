import { fireEvent, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import { currentInterval, formatClockTime } from '../format.js'
import { failure, fakeApi, prediction, renderAt } from './fakeApi.js'

const PAGES = [
  ['/', 'Dashboard'],
  ['/predict', 'Predict'],
  ['/compare', 'Model comparison'],
  ['/history', 'History'],
  ['/model', 'Model information'],
]

describe.each(PAGES)('%s', (path, heading) => {
  it('shows its heading and no errors', async () => {
    fakeApi()
    renderAt(path)
    expect(screen.getByRole('heading', { level: 1, name: heading })).toBeInTheDocument()
    await new Promise((r) => setTimeout(r, 20))
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('explains when the API cannot be reached', async () => {
    fakeApi()
    globalThis.fetch = async () => {
      throw new TypeError('offline')
    }
    renderAt(path)
    expect((await screen.findAllByRole('alert'))[0]).toHaveTextContent('Cannot reach the API')
  })
})

describe('Dashboard', () => {
  it('has an empty state for forecasts', async () => {
    fakeApi()
    renderAt('/')
    expect(await screen.findByText(/No forecasts yet/)).toBeInTheDocument()
    expect(screen.getByText('65 Wh')).toBeInTheDocument()
  })
})

async function fillReadings(user, value = '50') {
  const inputs = await screen.findAllByRole('spinbutton')
  expect(inputs).toHaveLength(6)
  for (const input of inputs) await user.type(input, value)
  return inputs
}

describe('Predict', () => {
  it('sends the readings most recent first and shows the result with its unit', async () => {
    const calls = fakeApi()
    const user = userEvent.setup()
    renderAt('/predict')
    const inputs = await fillReadings(user)
    await user.clear(inputs[0])
    await user.type(inputs[0], '90')
    await user.click(screen.getByRole('button', { name: 'Forecast' }))

    expect(await screen.findByText('123.4 Wh')).toBeInTheDocument()
    const sent = calls.find((c) => c.method === 'POST').body
    expect(sent.readings).toEqual([90, 50, 50, 50, 50, 50])
    expect(sent.source).toBe('manual')
    expect(sent.target_time).toMatch(/^\d{4}-\d\d-\d\dT\d\d:\d0:00$/)
  })

  it('compares a forecast loaded from history with the measured value', async () => {
    const calls = fakeApi()
    const user = userEvent.setup()
    renderAt('/predict')
    await user.click(await screen.findByRole('button', { name: 'Load readings' }))
    expect(screen.getAllByRole('spinbutton')[0]).toHaveValue(60)
    await user.click(screen.getByRole('button', { name: 'Forecast' }))

    expect(await screen.findByText('140 Wh')).toBeInTheDocument()
    expect(calls.find((c) => c.method === 'POST').body).toMatchObject({
      source: 'history',
      target_time: '2016-05-10T18:00:00',
    })
  })

  it('forgets the history source and measured value after an edit', async () => {
    const calls = fakeApi()
    const user = userEvent.setup()
    renderAt('/predict')
    await user.click(await screen.findByRole('button', { name: 'Load readings' }))
    await user.type(screen.getAllByRole('spinbutton')[0], '0')
    await user.click(screen.getByRole('button', { name: 'Forecast' }))

    expect(await screen.findByText('123.4 Wh')).toBeInTheDocument()
    expect(screen.queryByText('140 Wh')).not.toBeInTheDocument()
    expect(calls.find((c) => c.method === 'POST').body.source).toBe('manual')
  })

  it('does not send an incomplete or out-of-range form', async () => {
    const calls = fakeApi()
    const user = userEvent.setup()
    renderAt('/predict')
    await user.click(await screen.findByRole('button', { name: 'Forecast' }))
    await fillReadings(user, '5000')
    await user.click(screen.getByRole('button', { name: 'Forecast' }))
    expect(calls.filter((c) => c.method === 'POST')).toHaveLength(0)
  })

  it('shows the API explanation of a rejected request', async () => {
    fakeApi({
      'POST /predictions': failure(422, 'The request is not valid.', [
        { field: 'body.target_time', message: 'Bad time.' },
      ]),
    })
    const user = userEvent.setup()
    renderAt('/predict')
    await fillReadings(user)
    await user.click(screen.getByRole('button', { name: 'Forecast' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('target_time: Bad time.')
  })
})

describe('Predict while a request is running', () => {
  it('locks the inputs so the result matches them', async () => {
    fakeApi()
    const user = userEvent.setup()
    renderAt('/predict')
    const inputs = await fillReadings(user)
    globalThis.fetch = () => new Promise(() => {}) // never answers
    await user.click(screen.getByRole('button', { name: 'Forecast' }))
    expect(inputs[0]).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Load readings' })).toBeDisabled()
  })
})

describe('Model comparison', () => {
  it('marks the selected model and lists the baseline', async () => {
    fakeApi()
    renderAt('/compare')
    const table = await screen.findByRole('table', { name: 'Validation metrics' })
    expect(within(table).getByText('Selected')).toBeInTheDocument()
    expect(within(table).getByText('Baseline: median')).toBeInTheDocument()
  })
})

describe('History', () => {
  const page = (url) => {
    const offset = Number(url.searchParams.get('offset'))
    return { items: [{ ...prediction, id: offset + 7 }], total: 11, limit: 10, offset }
  }

  it('pages through results', async () => {
    const calls = fakeApi({ 'GET /predictions': page })
    const user = userEvent.setup()
    renderAt('/history')
    expect(await screen.findByText('1–1 of 11')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Next' }))
    expect(await screen.findByText('11–11 of 11')).toBeInTheDocument()
    expect(calls.at(-1).params.get('offset')).toBe('10')
  })

  it('sends date filters with a time zone', async () => {
    const calls = fakeApi({ 'GET /predictions': page })
    const user = userEvent.setup()
    renderAt('/history')
    await user.type(await screen.findByLabelText('Made from'), '2027-01-02')
    await screen.findByText('1–1 of 11')
    expect(calls.at(-1).params.get('created_from')).toMatch(/Z$/)
  })

  it('opens and closes the detail of one forecast', async () => {
    fakeApi({ 'GET /predictions': page })
    const user = userEvent.setup()
    renderAt('/history')
    await user.click(await screen.findByRole('button', { name: 'View forecast 7' }))
    const dialog = await screen.findByRole('dialog', { name: 'Forecast 7' })
    expect(await within(dialog).findByText('v-test')).toBeInTheDocument()
    await user.click(within(dialog).getByRole('button', { name: 'Close' }))
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })
})

describe('time formatting', () => {
  it('shows clock times as written', () => {
    expect(formatClockTime('2016-03-27T02:30:00')).toBe('2016-03-27 02:30')
  })

  it('rounds the current time down to ten minutes', () => {
    expect(currentInterval(new Date(2027, 0, 2, 9, 59, 30))).toBe('2027-01-02T09:50')
  })
})

describe('failures', () => {
  it('says so when the API takes too long, without hiding that it may have saved', async () => {
    fakeApi()
    const user = userEvent.setup()
    renderAt('/predict')
    await fillReadings(user)
    globalThis.fetch = async (url, { signal }) => {
      expect(signal).toBeDefined()
      throw new DOMException('slow', 'TimeoutError')
    }
    await user.click(screen.getByRole('button', { name: 'Forecast' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Check History')
  })

  it('keeps the menu working when a page cannot be drawn', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    fakeApi({ 'GET /models/comparison': {} })
    const user = userEvent.setup()
    renderAt('/compare')
    expect(await screen.findByRole('alert')).toHaveTextContent('could not be shown')
    await user.click(screen.getByRole('link', { name: 'Dashboard' }))
    expect(await screen.findByText(/No forecasts yet/)).toBeInTheDocument()
    vi.restoreAllMocks()
  })

  it('ignores a date filter it cannot read', async () => {
    const calls = fakeApi()
    renderAt('/history')
    const from = await screen.findByLabelText('Made from')
    fireEvent.change(from, { target: { value: '20270-01-01' } })
    await screen.findByText(/No forecasts/)
    expect(calls.every((c) => !c.params.has('created_from'))).toBe(true)
  })
})
