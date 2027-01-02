// SYNTHETIC API responses for component tests. None of these numbers are results.
import { render } from '@testing-library/react'
import { createElement } from 'react'
import { MemoryRouter } from 'react-router'
import { vi } from 'vitest'

import App from '../App.jsx'

const metrics = { mae: 1, mse: 4, rmse: 2, r2: 0.5 }
const model = {
  id: 1, name: 'Decision Tree', algorithm: 'decision_tree', version: 'v-test',
  is_selected: true, created_at: '2020-01-01T00:00:00Z',
  validation: { ...metrics, rmse_std: 0.1 }, test: metrics,
  fit_seconds: 0.1, hyperparameters: { max_depth: 3 },
}
const training = {
  id: 'run', dataset_name: 'Synthetic', dataset_sha256: '0'.repeat(64),
  train_start: '2020-01-01T00:00:00', train_end: '2020-01-02T00:00:00',
  test_start: '2020-01-03T00:00:00', test_end: '2020-01-04T00:00:00',
  feature_names: ['lag_1'], library_versions: { python: '3' },
}

export const prediction = {
  id: 7, predicted_wh: 123.4, unit: 'Wh', interval_minutes: 10,
  target_time: '2016-05-10T18:00:00', readings: [60, 50, 40, 30, 20, 10],
  source: 'manual', warnings: [], model, created_at: '2020-01-01T00:00:00Z',
}

const empty = { items: [], total: 0, limit: 5, offset: 0 }

export const responses = {
  'GET /dashboard/summary': {
    historical: {
      readings: 12, average_wh: 65, minimum_wh: 10, maximum_wh: 120,
      start: '2016-01-11T17:00:00', end: '2016-05-27T18:00:00',
    },
    predictions: { total: 0, average_wh: null, latest_at: null },
  },
  'GET /dashboard/consumption': [],
  'GET /dashboard/hour-profile': [],
  'GET /predictions': empty,
  'GET /predictions/7': prediction,
  'POST /predictions': prediction,
  'GET /readings/window': {
    target_time: '2016-05-10T18:00:00', readings: [60, 50, 40, 30, 20, 10], actual_wh: 140,
  },
  'GET /models': [model],
  'GET /models/comparison': {
    training,
    models: [model],
    baselines: [{ name: 'median', validation: metrics, test: metrics }],
  },
  'GET /models/selected': {
    model, training, loaded: true,
    input_rules: {
      readings: 6, order: 'most recent first', unit: 'Wh', interval_minutes: 10,
      minimum_wh: 0, maximum_wh: 2000, observed_minimum_wh: 10, observed_maximum_wh: 1080,
    },
  },
}

/** Replace fetch. A route value may be data, a function of the URL, or a Response. */
export function fakeApi(overrides = {}) {
  const routes = { ...responses, ...overrides }
  const calls = []
  vi.stubGlobal('fetch', async (input, options = {}) => {
    const url = new URL(input)
    const method = options.method ?? 'GET'
    const path = url.pathname.replace('/api/v1', '')
    calls.push({ method, path, params: url.searchParams, body: options.body && JSON.parse(options.body) })
    let value = routes[`${method} ${path}`]
    if (typeof value === 'function') value = value(url)
    if (value instanceof Response) return value.clone()
    if (value === undefined) throw new TypeError(`No fake for ${method} ${path}`)
    return Response.json(value)
  })
  return calls
}

export const failure = (status, message, details = []) =>
  Response.json({ error: { code: 'x', message, details } }, { status })

export const renderAt = (path) =>
  render(createElement(MemoryRouter, { initialEntries: [path] }, createElement(App)))
