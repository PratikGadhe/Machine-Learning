const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'

export class ApiError extends Error {
  constructor(message, status = 0, details = []) {
    super(message)
    this.status = status
    this.details = details
  }
}

const TIMEOUT_MS = 15000

async function request(path, options = {}) {
  const timeout = AbortSignal.timeout(TIMEOUT_MS)
  const signal = options.signal ? AbortSignal.any([options.signal, timeout]) : timeout
  let response
  try {
    response = await fetch(BASE_URL + path, { ...options, signal })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    if (error.name === 'TimeoutError') {
      // A request that saves something may still have succeeded.
      const advice = options.method === 'POST' ? ' Check History before trying again.' : ''
      throw new ApiError(`The API took too long to answer.${advice}`)
    }
    throw new ApiError('Cannot reach the API. Check that the backend is running.')
  }
  const body = await response.json().catch(() => null)
  if (!response.ok || body === null) {
    throw new ApiError(
      body?.error?.message ?? `The API returned status ${response.status}.`,
      response.status,
      body?.error?.details,
    )
  }
  return body
}

/** Build a query string, leaving out empty values. */
export function query(params) {
  const entries = Object.entries(params).filter(([, v]) => v !== '' && v != null)
  return entries.length ? `?${new URLSearchParams(entries)}` : ''
}

export const api = {
  summary: (signal) => request('/dashboard/summary', { signal }),
  dailyConsumption: (signal) => request('/dashboard/consumption?interval=day', { signal }),
  hourProfile: (signal) => request('/dashboard/hour-profile', { signal }),
  predictions: (params, signal) => request(`/predictions${query(params)}`, { signal }),
  prediction: (id, signal) => request(`/predictions/${id}`, { signal }),
  createPrediction: (payload) =>
    request('/predictions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  readingWindow: (at) => request(`/readings/window${query({ at })}`),
  models: (signal) => request('/models', { signal }),
  comparison: (signal) => request('/models/comparison', { signal }),
  selectedModel: (signal) => request('/models/selected', { signal }),
}
