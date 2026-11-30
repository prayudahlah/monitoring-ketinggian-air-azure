type BrandMarkProps = {
  className?: string
}

export function BrandMark({ className = 'h-8 w-8' }: BrandMarkProps) {
  return (
    <svg
      aria-hidden="true"
      className={className}
      fill="none"
      viewBox="0 0 40 40"
      xmlns="http://www.w3.org/2000/svg"
    >
      <rect width="40" height="40" rx="10" fill="#0B3B60" />
      <path
        d="M7 25.5c4.2 0 4.2-3 8.4-3s4.2 3 8.4 3 4.2-3 8.4-3"
        stroke="#FFFFFF"
        strokeLinecap="round"
        strokeWidth="2.4"
      />
      <path
        d="M7 18.5c4.2 0 4.2-3 8.4-3s4.2 3 8.4 3 4.2-3 8.4-3"
        stroke="#22D3EE"
        strokeLinecap="round"
        strokeWidth="2.4"
      />
      <path
        d="M7 32.5c4.2 0 4.2-3 8.4-3s4.2 3 8.4 3 4.2-3 8.4-3"
        stroke="#FFFFFF"
        strokeLinecap="round"
        strokeOpacity="0.45"
        strokeWidth="2.4"
      />
    </svg>
  )
}

export function BrandWordmark({ compact = false }: { compact?: boolean }) {
  return (
    <span className="flex items-center gap-2.5">
      <BrandMark className={compact ? 'h-8 w-8' : 'h-9 w-9'} />
      <span className="min-w-0 truncate text-sm font-semibold tracking-tight text-primary sm:text-base">
        Monitoring Ketinggian Air
      </span>
    </span>
  )
}

export function Monogram() {
  return (
    <span
      aria-hidden="true"
      className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary font-mono text-[11px] font-semibold tracking-tight text-on-primary"
      title="Prototipe penelitian"
    >
      MH
    </span>
  )
}
