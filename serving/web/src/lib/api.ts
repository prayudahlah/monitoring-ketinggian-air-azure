import type { DashboardData } from '../data/mock'
import type { Horizon, RangeHours } from '../data/stations'

const BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? ''

type ApiDashboard = Omit<DashboardData, 'updatedAt' | 'metrics'> & {
  updatedAt: number
  metrics: DashboardData['metrics']
}

export async function fetchDashboard(
  stationId: string,
  horizon: Horizon,
  range: RangeHours,
): Promise<DashboardData> {
  const response = await fetch(
    `${BASE}/dashboard?station_id=${encodeURIComponent(stationId)}&horizon=${horizon}&hours=${range}`,
  )
  if (!response.ok) {
    throw new Error(`API ${response.status}`)
  }
  const payload = (await response.json()) as ApiDashboard
  return {
    ...payload,
    updatedAt: new Date(payload.updatedAt),
    metrics: payload.metrics ?? null,
  }
}
