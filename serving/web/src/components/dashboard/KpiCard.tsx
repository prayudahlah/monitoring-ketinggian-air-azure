import type { LucideIcon } from 'lucide-react'

type KpiCardProps = {
  label: string
  value: string
  unit?: string
  caption: string
  icon: LucideIcon
  accent?: boolean
  chip?: string
}

export function KpiCard({
  label,
  value,
  unit,
  caption,
  icon: Icon,
  accent = false,
  chip,
}: KpiCardProps) {
  return (
    <div className="card flex min-h-[112px] min-w-0 flex-col justify-between p-3.5 sm:p-4">
      <div className="flex min-w-0 items-start justify-between gap-2">
        <span
          className={`min-w-0 text-[10px] font-semibold uppercase leading-4 tracking-wider sm:text-[11px] ${
            accent ? 'text-secondary' : 'text-on-surface-variant'
          }`}
        >
          {label}
        </span>
        {chip ? (
          <span className="hidden shrink-0 items-center rounded bg-secondary-fixed px-1.5 py-0.5 font-mono text-[9px] font-medium text-on-secondary-fixed sm:inline-flex sm:text-[10px]">
            {chip}
          </span>
        ) : (
          <Icon
            aria-hidden="true"
            className={`h-4 w-4 shrink-0 ${accent ? 'text-secondary' : 'text-outline'}`}
          />
        )}
      </div>

      <div className="my-1.5 flex min-w-0 items-baseline gap-1.5">
        <span className="whitespace-nowrap font-mono text-[24px] font-bold leading-none tracking-[-0.04em] text-primary sm:text-[28px]">
          {value}
        </span>
        {unit ? (
          <span className="text-[10px] font-bold uppercase tracking-wider text-on-surface-variant">
            {unit}
          </span>
        ) : null}
      </div>

      <span className="text-[10px] leading-4 text-on-surface-variant sm:text-[11px]">
        {caption}
      </span>
    </div>
  )
}
