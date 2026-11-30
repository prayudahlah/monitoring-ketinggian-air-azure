import { useSearchParams } from 'react-router-dom'
import {
  parseHorizon,
  parseStationId,
  type Horizon,
} from '../data/stations'

export function useDashboardParams() {
  const [searchParams, setSearchParams] = useSearchParams()

  const stationId = parseStationId(searchParams.get('station'))
  const horizon = parseHorizon(searchParams.get('horizon'))
  const demo = searchParams.get('demo') === '1'

  function updateParam(key: string, value: string | null) {
    const next = new URLSearchParams(searchParams)
    if (value) {
      next.set(key, value)
    } else {
      next.delete(key)
    }
    setSearchParams(next, { replace: true })
  }

  return {
    stationId,
    horizon,
    demo,
    setStationId: (id: string) => updateParam('station', id),
    setHorizon: (nextHorizon: Horizon) => updateParam('horizon', String(nextHorizon)),
    setDemo: (enabled: boolean) => updateParam('demo', enabled ? '1' : null),
  }
}
