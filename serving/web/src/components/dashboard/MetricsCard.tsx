import type { ModelMetrics } from '../../data/stations'
import { formatMetric, formatSigned } from '../../lib/format'

type MetricsCardProps = {
  metrics: ModelMetrics | null
  demo: boolean
}

type MetricItem = {
  label: string
  value: string
  span?: string
}

export function MetricsCard({ metrics, demo }: MetricsCardProps) {
  const items: MetricItem[] = [
    { label: 'MAE', value: metrics ? `${formatMetric(metrics.mae)} ft` : '—' },
    { label: 'RMSE', value: metrics ? `${formatMetric(metrics.rmse)} ft` : '—' },
    { label: 'BIAS', value: metrics ? formatSigned(metrics.bias) : '—' },
    { label: 'NSE', value: metrics ? formatMetric(metrics.nse) : '—' },
    { label: 'KGE', value: metrics ? formatMetric(metrics.kge) : '—', span: 'col-span-2' },
  ]

  return (
    <div className="card p-3.5 sm:p-4">
      <div className="mb-2 flex items-center justify-between gap-2 border-b border-outline-variant/30 pb-2">
        <h2 className="text-sm font-semibold text-primary">Metrik model</h2>
        <span className="font-mono text-[10px] text-secondary">LightGBM</span>
      </div>

      <div className="grid grid-cols-3 gap-1.5">
        {items.map((item) => (
          <div
            className={`rounded-lg bg-surface-container-low p-1.5 text-center ${item.span ?? ''}`}
            key={item.label}
          >
            <span className="block font-mono text-[9px] text-on-surface-variant">
              {item.label}
            </span>
            <span className="mt-0.5 block font-mono text-[11px] font-semibold text-on-surface">
              {item.value}
            </span>
          </div>
        ))}
      </div>

      <p className="mt-2 text-right text-[10px] text-on-surface-variant">
        {demo ? 'Selection · data contoh' : 'Selection'}
      </p>
    </div>
  )
}
