const FEET_TO_METERS = 0.3048

export function round2(value: number): number {
  return Math.round(value * 100) / 100
}

export function formatFeet(value: number | null | undefined, digits = 2): string {
  return value == null ? '— ft' : `${value.toFixed(digits)} ft`
}

export function formatCfs(value: number | null | undefined): string {
  return value == null ? '— cfs' : `${Math.round(value).toLocaleString('id-ID')} cfs`
}

export function formatSigned(value: number | null | undefined, unit = 'ft', digits = 2): string {
  if (value == null) return `— ${unit}`
  const sign = value > 0 ? '+' : ''
  return `${sign}${value.toFixed(digits)} ${unit}`
}

export function formatMetric(value: number | null | undefined, digits = 2): string {
  return value == null ? '—' : value.toFixed(digits)
}

export function formatMeters(feet: number): string {
  return `${(feet * FEET_TO_METERS).toFixed(2)} m`
}

export function formatTooltipValue(feet: number): string {
  return `${feet.toFixed(2)} ft (${formatMeters(feet)})`
}

export function formatCompactNumber(value: number): string {
  return new Intl.NumberFormat('id-ID').format(value)
}
