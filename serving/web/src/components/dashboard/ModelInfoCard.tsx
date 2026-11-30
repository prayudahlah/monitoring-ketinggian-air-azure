import type { DashboardModel } from '../../data/mock'

type ModelInfoCardProps = {
  model: DashboardModel | null
  fallbackName: string
}

export function ModelInfoCard({ model, fallbackName }: ModelInfoCardProps) {
  const rows = [
    {
      label: 'Model',
      value: (
        <span className="rounded bg-surface-container px-1.5 py-0.5 font-mono text-[9px] text-on-surface sm:text-[10px]">
          {model?.name ?? fallbackName}
        </span>
      ),
    },
    { label: 'Versi', value: model?.version ?? '—' },
    { label: 'Fitur', value: `${model?.features ?? 48} prediktor` },
    { label: 'Dilatih', value: model?.trainedAt ?? '—' },
  ]

  return (
    <div className="card p-3.5 sm:p-4">
      <h2 className="mb-2 border-b border-outline-variant/30 pb-2 text-sm font-semibold text-primary">
        Informasi model
      </h2>
      <dl className="space-y-1.5">
        {rows.map((row) => (
          <div
            className="flex items-center justify-between gap-3 text-[11px]"
            key={row.label}
          >
            <dt className="text-on-surface-variant">{row.label}:</dt>
            <dd className="text-right font-mono text-[10px] text-on-surface sm:text-[11px]">
              {row.value}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  )
}
