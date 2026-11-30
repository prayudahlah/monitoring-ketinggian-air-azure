import { ChevronDown, Clock, RefreshCw, Sparkles, Waves } from 'lucide-react'
import { HORIZONS, STATIONS, type Horizon, type Station } from '../../data/stations'

type DashboardHeaderProps = {
  station: Station
  horizon: Horizon
  demo: boolean
  lastUpdated: string
  refreshing: boolean
  message: string
  onStationChange: (stationId: string) => void
  onHorizonChange: (horizon: Horizon) => void
  onRefresh: () => void
  onToggleDemo: () => void
}

export function DashboardHeader({
  station,
  horizon,
  demo,
  lastUpdated,
  refreshing,
  message,
  onStationChange,
  onHorizonChange,
  onRefresh,
  onToggleDemo,
}: DashboardHeaderProps) {
  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-col gap-2 md:flex-row md:items-start md:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-[10px] uppercase tracking-[0.18em] text-secondary">
              Dashboard
            </span>
            <h1 className="text-lg font-semibold tracking-tight text-primary sm:text-2xl">
              Prediksi Ketinggian Air
            </h1>
            {demo ? (
              <button
                aria-pressed="true"
                className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 font-mono text-[10px] font-medium text-amber-900 transition-colors hover:bg-amber-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-tertiary-fixed focus-visible:ring-offset-2"
                onClick={onToggleDemo}
                title="Matikan data contoh"
                type="button"
              >
                <Sparkles className="h-3 w-3" aria-hidden="true" />
                Data contoh
              </button>
            ) : null}
          </div>
          <p className="mt-1 text-sm text-on-surface-variant">
            Observasi dan prediksi untuk tiga stasiun USGS di California.
          </p>
        </div>

        <div className="flex items-center gap-2 text-on-surface-variant">
          <Clock className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span className="text-xs">
            Terakhir diperbarui:{' '}
            <span className="font-mono text-[11px] text-on-surface">{lastUpdated}</span>
          </span>
        </div>
      </div>

      <div className="card flex flex-col gap-2 p-2.5 sm:p-3 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex w-full min-w-0 items-center gap-2 lg:max-w-xl">
          <Waves className="h-5 w-5 shrink-0 text-secondary" aria-hidden="true" />
          <div className="relative min-w-0 flex-1">
            <label className="sr-only" htmlFor="station-select">
              Pilih stasiun
            </label>
            <select
              className="field min-w-0 appearance-none bg-surface-container-low py-2 pl-3 pr-9 text-xs sm:text-sm"
              id="station-select"
              onChange={(event) => onStationChange(event.target.value)}
              value={station.id}
            >
              {STATIONS.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.id} · {item.name}
                </option>
              ))}
            </select>
            <ChevronDown
              aria-hidden="true"
              className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-on-surface-variant"
            />
          </div>
        </div>

        <div className="flex items-center justify-between gap-2 sm:justify-end">
          <div
            aria-label="Horizon prediksi"
            className="inline-flex rounded-[10px] bg-surface-container-low p-1"
            role="group"
          >
            {HORIZONS.map((item) => (
              <button
                aria-pressed={horizon === item}
                className={`rounded-md px-2.5 py-1.5 font-mono text-[11px] font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-tertiary-fixed ${
                  horizon === item
                    ? 'bg-primary text-on-primary shadow-sm'
                    : 'text-on-surface-variant hover:text-primary'
                }`}
                key={item}
                onClick={() => onHorizonChange(item)}
                type="button"
              >
                H+{item}
              </button>
            ))}
          </div>

          <button
            aria-label="Muat ulang data"
            className="inline-flex h-9 w-9 items-center justify-center rounded-[10px] bg-surface-container-low text-primary transition-colors hover:bg-surface-container focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-tertiary-fixed focus-visible:ring-offset-2 disabled:cursor-wait disabled:opacity-60"
            disabled={refreshing}
            onClick={onRefresh}
            title="Muat ulang data telemetri"
            type="button"
          >
            <RefreshCw
              className={`h-4 w-4 ${refreshing ? 'animate-spin' : ''}`}
              aria-hidden="true"
            />
          </button>
        </div>
      </div>

      <p aria-live="polite" className="min-h-4 text-xs text-secondary">
        {message}
      </p>
    </div>
  )
}
