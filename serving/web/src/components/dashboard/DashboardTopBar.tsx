import { ArrowLeft } from 'lucide-react'
import { Link } from 'react-router-dom'
import { BrandMark, Monogram } from '../BrandMark'

export function DashboardTopBar() {
  return (
    <header className="sticky top-0 z-40 w-full border-b border-outline-variant/70 bg-surface-container-lowest">
      <div className="mx-auto flex h-[72px] max-w-[1200px] items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
        <div className="flex min-w-0 items-center gap-3">
          <Link
            aria-label="Monitoring Ketinggian Air - beranda"
            className="flex min-w-0 items-center gap-2.5"
            to="/"
          >
            <BrandMark className="h-8 w-8 shrink-0" />
            <span className="min-w-0 truncate text-sm font-semibold tracking-tight text-primary sm:text-base">
              Monitoring Ketinggian Air
            </span>
          </Link>
          <span className="hidden h-6 w-px bg-outline-variant lg:block" aria-hidden="true" />
          <div className="hidden items-center gap-1.5 lg:flex">
            <span className="font-mono text-[11px] text-primary">TELEMETRI HIDROLOGI</span>
            <span className="text-[11px] text-on-surface-variant">| Mode Analisis</span>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-3">
          <Link
            className="inline-flex items-center gap-1.5 text-sm font-medium text-secondary transition-colors hover:text-primary"
            to="/"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            <span className="hidden sm:inline">Kembali ke beranda</span>
            <span className="sm:hidden">Beranda</span>
          </Link>
          <Monogram />
        </div>
      </div>
    </header>
  )
}
