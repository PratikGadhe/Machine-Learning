import { useCallback, useEffect, useState } from 'react'

/**
 * Run `load(signal)` on mount and whenever `key` changes.
 * A response for an old key is never shown under a new one.
 */
export function useApi(load, key = '') {
  const [attempt, setAttempt] = useState(0)
  const [state, setState] = useState({ key: null })
  const current = `${key}#${attempt}`

  useEffect(() => {
    const controller = new AbortController()
    load(controller.signal).then(
      (data) => !controller.signal.aborted && setState({ key: current, data }),
      (error) => !controller.signal.aborted && setState({ key: current, error }),
    )
    return () => controller.abort()
    // `load` is a new function on every render; `current` says when to reload.
  }, [current])

  const reload = useCallback(() => setAttempt((n) => n + 1), [])
  const loading = state.key !== current
  return {
    data: loading ? undefined : state.data,
    error: loading ? undefined : state.error,
    loading,
    reload,
  }
}
