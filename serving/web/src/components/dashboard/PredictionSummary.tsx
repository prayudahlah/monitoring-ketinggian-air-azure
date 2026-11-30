import type { PredictionPoint } from '../../data/mock'
import type { Horizon } from '../../data/stations'
import { formatTargetLabel } from '../../lib/datetime'

type PredictionSummaryProps = {
  predictions: PredictionPoint[] | null
  horizon: Horizon
}

export function PredictionSummary({ predictions, horizon }: PredictionSummaryProps) {
  return (
    <div className="card p-3.5 sm:p-4">
      <div className="mb-2 flex items-center justify-between gap-2 border-b border-outline-variant/30 pb-2">
        <h2 className="text-sm font-semibold text-primary">Ringkasan prediksi</h2>
        <span className="font-mono text-[10px] text-on-surface-variant">Tahap ft</span>
      </div>

      <div className="space-y-1">
        {[1, 6, 24].map((targetHorizon) => {
          const prediction = predictions?.find((item) => item.horizon === targetHorizon)
          const selected = horizon === targetHorizon
          return (
            <div
              className={`flex items-center justify-between gap-2 rounded-lg px-2.5 py-1.5 transition-colors ${
                selected
                  ? 'bg-surface-container text-primary'
                  : 'hover:bg-surface-container-low'
              }`}
              key={targetHorizon}
            >
              <div className="flex items-center gap-2">
                <span
                  className={`w-8 font-mono text-[11px] ${
                    selected ? 'font-bold' : 'font-semibold'
                  }`}
                >
                  H+{targetHorizon}
                </span>
                <span
                  className={`font-mono text-[10px] ${
                    selected ? 'font-medium text-secondary' : 'text-on-surface-variant'
                  }`}
                >
                  {prediction ? formatTargetLabel(prediction.t) : '— WIB'}
                </span>
              </div>
              <span
                className={`font-mono text-[11px] ${
                  selected ? 'font-bold text-primary' : 'font-medium text-on-surface'
                }`}
              >
                {prediction ? `${prediction.value.toFixed(2)} ft` : '— ft'}
              </span>
            </div>
          )
        })}
      </div>
    </div>
  )
}
