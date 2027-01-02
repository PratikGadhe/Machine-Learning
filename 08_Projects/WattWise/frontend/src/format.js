const number = new Intl.NumberFormat('en', { maximumFractionDigits: 1 })

export const formatNumber = (value) => (value == null ? '–' : number.format(value))

export const formatWh = (value) => (value == null ? '–' : `${number.format(value)} Wh`)

/**
 * Dataset and target times are local clock times with no time zone. Show them as
 * written; converting them through Date could shift them.
 */
export const formatClockTime = (value) => (value ? value.slice(0, 16).replace('T', ' ') : '–')

/** `created_at` has a zone, so show it in the viewer's own time. */
export const formatInstant = (value) =>
  value
    ? new Date(value).toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short' })
    : '–'

/** The current local time rounded down to 10 minutes, for a datetime-local input. */
export function currentInterval(now = new Date()) {
  const pad = (n) => String(n).padStart(2, '0')
  const minutes = Math.floor(now.getMinutes() / 10) * 10
  return (
    `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}` +
    `T${pad(now.getHours())}:${pad(minutes)}`
  )
}
