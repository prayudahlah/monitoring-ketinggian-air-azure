import {
  ArrowDown,
  BrainCircuit,
  Cloud,
  LayoutDashboard,
  Waves,
} from 'lucide-react'

function Connector() {
  return (
    <div className="flex justify-center py-0.5 text-outline-variant">
      <ArrowDown className="h-4 w-4" aria-hidden="true" />
    </div>
  )
}

export function PipelineCard() {
  return (
    <div className="card relative overflow-hidden p-5 sm:p-6">
      <div className="flex items-center justify-between border-b border-outline-variant/40 pb-3">
        <span className="mono-label font-semibold uppercase tracking-wider">
          Arsitektur Pipeline Data
        </span>
        <span className="font-mono text-[10px] text-on-surface-variant">Azure</span>
      </div>

      <div className="mt-4 flex flex-col">
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          <div className="flex min-w-0 items-center justify-between gap-2 rounded-lg bg-surface-container-low p-2.5">
            <div className="flex min-w-0 items-center gap-2">
              <Waves className="h-4 w-4 shrink-0 text-secondary" aria-hidden="true" />
              <span className="whitespace-nowrap text-[13px] font-semibold text-primary sm:text-sm">
                USGS
              </span>
            </div>
            <span className="whitespace-nowrap font-mono text-[9px] text-on-surface-variant sm:text-[10px]">
              Streamflow
            </span>
          </div>
          <div className="flex min-w-0 items-center justify-between gap-2 rounded-lg bg-surface-container-low p-2.5">
            <div className="flex min-w-0 items-center gap-2">
              <Cloud className="h-4 w-4 shrink-0 text-secondary" aria-hidden="true" />
              <span className="whitespace-nowrap text-[13px] font-semibold text-primary sm:text-sm">
                Open-Meteo
              </span>
            </div>
            <span className="whitespace-nowrap font-mono text-[9px] text-on-surface-variant sm:text-[10px]">
              Meteorologi
            </span>
          </div>
        </div>

        <Connector />

        <div className="rounded-lg bg-surface-container-low p-2.5">
          <div className="flex items-center justify-between text-[11px] text-on-surface-variant">
            <span className="font-semibold text-primary">Azure Data Lakehouse</span>
            <span className="font-mono">Gen2</span>
          </div>
          <div className="mt-2 grid grid-cols-3 gap-1.5 text-center">
            <div className="rounded bg-surface-container-lowest px-1.5 py-2">
              <span className="block font-mono text-[10px] font-semibold text-primary">
                Bronze
              </span>
              <span className="mt-0.5 block text-[10px] leading-tight text-on-surface-variant">
                Raw JSON
              </span>
            </div>
            <div className="rounded bg-surface-container-lowest px-1.5 py-2">
              <span className="block font-mono text-[10px] font-semibold text-secondary">
                Silver
              </span>
              <span className="mt-0.5 block text-[10px] leading-tight text-on-surface-variant">
                Cleaned &amp; Valid
              </span>
            </div>
            <div className="rounded bg-surface-container-lowest px-1.5 py-2">
              <span className="block font-mono text-[10px] font-semibold text-primary">
                Gold
              </span>
              <span className="mt-0.5 block text-[10px] leading-tight text-on-surface-variant">
                48 Features
              </span>
            </div>
          </div>
        </div>

        <Connector />

        <div className="flex items-center justify-between rounded-lg bg-primary p-2.5 text-on-primary">
          <div className="flex items-center gap-2">
            <BrainCircuit className="h-4 w-4 text-secondary-fixed" aria-hidden="true" />
            <span className="text-sm font-semibold">LightGBM Regressor</span>
          </div>
          <span className="font-mono text-[10px] text-secondary-fixed">9 model</span>
        </div>

        <Connector />

        <div className="flex items-center justify-between rounded-lg bg-surface-container-high p-2.5">
          <div className="flex items-center gap-2">
            <LayoutDashboard className="h-4 w-4 text-secondary" aria-hidden="true" />
            <span className="text-sm font-semibold text-primary">Dashboard Telemetri</span>
          </div>
          <span className="font-mono text-[10px] font-medium text-secondary">
            H+1 · H+6 · H+24
          </span>
        </div>
      </div>

      <div className="mt-4 flex items-center justify-between rounded-lg bg-surface-container-low px-3 py-2">
        <span className="font-mono text-[10px] font-semibold text-secondary">3 stasiun</span>
        <span className="text-[10px] text-outline-variant">·</span>
        <span className="font-mono text-[10px] font-semibold text-secondary">9 model</span>
        <span className="text-[10px] text-outline-variant">·</span>
        <span className="font-mono text-[10px] font-semibold text-secondary">48 fitur</span>
      </div>
    </div>
  )
}
