export const HORIZONS = [1, 6, 24] as const
export type Horizon = (typeof HORIZONS)[number]

export const RANGE_OPTIONS = [
  { value: 24, label: '24J' },
  { value: 72, label: '72J' },
  { value: 168, label: '7H' },
  { value: 720, label: '30H' },
] as const
export type RangeHours = (typeof RANGE_OPTIONS)[number]['value']

export type ModelMetrics = {
  mae: number
  rmse: number
  bias: number
  nse: number
  kge: number
}

export type Station = {
  id: string
  name: string
  latitude: number
  longitude: number
  coordinateLabel: string
  currentStage: number
  discharge: number
  trend: number
  amplitude: number
  phase: number
  seed: number
  trainedAt: string
  predictionOffsets: Record<Horizon, number>
  metrics: Record<Horizon, ModelMetrics>
}

export const STATIONS: Station[] = [
  {
    id: '11525670',
    name: 'Indian C near Douglas City, CA',
    latitude: 40.6518,
    longitude: -122.9144,
    coordinateLabel: '40.6518° N, 122.9144° W',
    currentStage: 3.42,
    discharge: 212,
    trend: 0.32,
    amplitude: 0.035,
    phase: 0.9,
    seed: 11,
    trainedAt: '20 Nov 2026',
    predictionOffsets: { 1: 0.06, 6: 0.19, 24: 0.13 },
    metrics: {
      1: { mae: 0.08, rmse: 0.12, bias: 0.01, nse: 0.9, kge: 0.86 },
      6: { mae: 0.11, rmse: 0.16, bias: 0.02, nse: 0.86, kge: 0.81 },
      24: { mae: 0.18, rmse: 0.24, bias: -0.03, nse: 0.74, kge: 0.69 },
    },
  },
  {
    id: '11150500',
    name: 'Salinas River near Bradley, CA',
    latitude: 35.9302,
    longitude: -120.8688,
    coordinateLabel: '35.9302° N, 120.8688° W',
    currentStage: 2.18,
    discharge: 96,
    trend: -0.09,
    amplitude: 0.02,
    phase: 2.1,
    seed: 23,
    trainedAt: '21 Nov 2026',
    predictionOffsets: { 1: -0.02, 6: -0.05, 24: -0.03 },
    metrics: {
      1: { mae: 0.07, rmse: 0.1, bias: 0.0, nse: 0.91, kge: 0.88 },
      6: { mae: 0.1, rmse: 0.14, bias: 0.01, nse: 0.87, kge: 0.83 },
      24: { mae: 0.16, rmse: 0.21, bias: -0.02, nse: 0.77, kge: 0.72 },
    },
  },
  {
    id: '11454000',
    name: 'Putah Creek near Winters, CA',
    latitude: 38.5152,
    longitude: -122.0819,
    coordinateLabel: '38.5152° N, 122.0819° W',
    currentStage: 4.05,
    discharge: 340,
    trend: 0.18,
    amplitude: 0.05,
    phase: 4.2,
    seed: 37,
    trainedAt: '22 Nov 2026',
    predictionOffsets: { 1: 0.02, 6: 0.1, 24: 0.07 },
    metrics: {
      1: { mae: 0.12, rmse: 0.17, bias: -0.01, nse: 0.85, kge: 0.8 },
      6: { mae: 0.15, rmse: 0.21, bias: 0.03, nse: 0.81, kge: 0.76 },
      24: { mae: 0.22, rmse: 0.3, bias: -0.04, nse: 0.69, kge: 0.64 },
    },
  },
]

export function isHorizon(value: number): value is Horizon {
  return HORIZONS.includes(value as Horizon)
}

export function parseHorizon(value: string | null): Horizon {
  const parsed = Number(value)
  return Number.isFinite(parsed) && isHorizon(parsed) ? parsed : 6
}

export function parseStationId(value: string | null): string {
  return STATIONS.some((station) => station.id === value) ? (value as string) : STATIONS[0].id
}

export function getStation(stationId: string): Station {
  return STATIONS.find((station) => station.id === stationId) ?? STATIONS[0]
}

export function parseRange(value: string | null): RangeHours {
  const parsed = Number(value)
  return RANGE_OPTIONS.some((option) => option.value === parsed)
    ? (parsed as RangeHours)
    : 72
}
