export const TIME_ZONE = 'Asia/Jakarta'
export const HOUR_MS = 60 * 60 * 1000

/** Fixed "now" for the approved demo design. */
export const DEMO_NOW = new Date('2026-11-24T06:00:00+07:00')

const dayMonthFormatter = new Intl.DateTimeFormat('id-ID', {
  day: '2-digit',
  month: 'short',
  timeZone: TIME_ZONE,
})

const dateFormatter = new Intl.DateTimeFormat('id-ID', {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
  timeZone: TIME_ZONE,
})

const clockFormatter = new Intl.DateTimeFormat('id-ID', {
  hour: '2-digit',
  minute: '2-digit',
  hour12: false,
  timeZone: TIME_ZONE,
})

const dateKeyFormatter = new Intl.DateTimeFormat('en-CA', {
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  timeZone: TIME_ZONE,
})

function normalizeClock(value: string): string {
  return value.replace('.', ':')
}

export function formatWibClock(date: Date | number): string {
  return normalizeClock(clockFormatter.format(date))
}

export function formatWibDay(date: Date | number): string {
  return dayMonthFormatter.format(date)
}

export function formatWibDate(date: Date | number): string {
  return dateFormatter.format(date)
}

export function formatWibDateTime(date: Date | number): string {
  return `${dateFormatter.format(date)}, ${formatWibClock(date)} WIB`
}

export function formatWibTime(date: Date | number): string {
  return `${formatWibClock(date)} WIB`
}

export function formatWibDateKey(date: Date | number): string {
  return dateKeyFormatter.format(date)
}

export function isSameWibDay(a: Date | number, b: Date | number): boolean {
  return formatWibDateKey(a) === formatWibDateKey(b)
}

export function isNextWibDay(a: Date | number, b: Date | number): boolean {
  const nextDay = new Date(new Date(b).getTime() + 24 * HOUR_MS)
  return formatWibDateKey(a) === formatWibDateKey(nextDay)
}

export function formatTargetLabel(date: Date | number, now: Date | number = DEMO_NOW): string {
  if (isSameWibDay(date, now)) {
    return formatWibTime(date)
  }
  if (isNextWibDay(date, now)) {
    return `${formatWibClock(date)} besok`
  }
  return `${formatWibDay(date)} ${formatWibTime(date)}`
}

export function formatChartNow(date: Date | number = DEMO_NOW): string {
  return `${formatWibDay(date)} ${formatWibClock(date)} (Sekarang)`
}

export function addHours(date: Date | number, hours: number): Date {
  return new Date(new Date(date).getTime() + hours * HOUR_MS)
}
