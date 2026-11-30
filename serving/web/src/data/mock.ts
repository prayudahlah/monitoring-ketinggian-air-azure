import { DEMO_NOW, HOUR_MS } from '../lib/datetime'
import {
  HORIZONS,
  type Horizon,
  type ModelMetrics,
  type Station,
} from './stations'

export type ObservedPoint = {
  t: number
  value: number
}

export type PredictionPoint = {
  horizon: Horizon
  t: number
  value: number
}

export type DashboardModel = {
  name: string
  version: string
  features: number
  trainedAt: string
}

export type DashboardData = {
  station: Station
  horizon: Horizon
  observed: ObservedPoint[]
  predictions: PredictionPoint[]
  currentStage: number
  change6h: number
  change24h: number
  discharge: number
  metrics: ModelMetrics | null
  model: DashboardModel
  updatedAt: Date
}

function mulberry32(seed: number) {
  let state = seed >>> 0
  return () => {
    state = (state + 0x6d2b79f5) >>> 0
    let value = state
    value = Math.imul(value ^ (value >>> 15), value | 1)
    value ^= value + Math.imul(value ^ (value >>> 7), value | 61)
    return ((value ^ (value >>> 14)) >>> 0) / 4294967296
  }
}

export function round2(value: number): number {
  return Math.round(value * 100) / 100
}

function buildObserved(station: Station): ObservedPoint[] {
  const count = 73
  const random = mulberry32(station.seed)
  const raw = Array.from({ length: count }, (_, index) => {
    const progress = index / (count - 1)
    const trendShape = Math.pow(progress, 2.2) * station.trend
    const wave = Math.sin(progress * Math.PI * 3 + station.phase) * station.amplitude
    const jitter = (random() - 0.5) * 0.012
    return trendShape + wave + jitter
  })

  const lastOffset = raw[count - 1]
  return raw.map((offset, index) => ({
    t: DEMO_NOW.getTime() - (count - 1 - index) * HOUR_MS,
    value: Number((station.currentStage + offset - lastOffset).toFixed(3)),
  }))
}

export function buildDashboardData(station: Station, horizon: Horizon): DashboardData {
  const observed = buildObserved(station)
  const predictions: PredictionPoint[] = HORIZONS.map((targetHorizon) => ({
    horizon: targetHorizon,
    t: DEMO_NOW.getTime() + targetHorizon * HOUR_MS,
    value: round2(station.currentStage + station.predictionOffsets[targetHorizon]),
  }))

  const currentStage = round2(station.currentStage)
  const stage24hAgo = observed[48]?.value ?? currentStage
  const stage6hAgo = observed[66]?.value ?? currentStage

  return {
    station,
    horizon,
    observed,
    predictions,
    currentStage,
    change6h: round2(currentStage - stage6hAgo),
    change24h: round2(currentStage - stage24hAgo),
    discharge: station.discharge,
    metrics: station.metrics[horizon],
    model: {
      name: `hydrology-${station.id}-h${horizon}`,
      version: 'v1',
      features: 48,
      trainedAt: station.trainedAt,
    },
    updatedAt: DEMO_NOW,
  }
}
