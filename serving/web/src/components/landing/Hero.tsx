import { ChevronDown, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'
import { PipelineCard } from './PipelineCard'

export function Hero() {
  return (
    <section
      className="grid grid-cols-1 items-center gap-10 py-14 lg:grid-cols-12 lg:gap-6 lg:py-24"
      id="top"
    >
      <div className="flex min-w-0 flex-col items-start lg:col-span-7 lg:pr-4">
        <div className="mb-5 inline-flex max-w-full items-center gap-2 rounded-full bg-surface-container-low px-3 py-1.5">
          <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-secondary" aria-hidden="true" />
          <span className="min-w-0 font-mono text-[9px] font-semibold uppercase leading-4 tracking-[0.12em] text-secondary sm:text-[10px] sm:tracking-[0.14em]">
            Teknologi Cloud untuk Big Data dan Data Analitik
          </span>
        </div>

        <h1 className="max-w-[680px] break-words text-[28px] font-bold leading-9 tracking-[-0.03em] text-primary sm:text-4xl sm:leading-[44px]">
          Monitoring Ketinggian Air
        </h1>

        <p className="mt-5 max-w-[580px] break-words text-base leading-6 text-on-surface-variant">
          Tiga stasiun USGS di California dan prediksi gage height dari model
          LightGBM yang dilatih di Microsoft Azure.
        </p>

        <div className="mt-8 flex flex-wrap items-center gap-3">
          <Link className="btn-primary" to="/dashboard">
            Buka Dashboard
          </Link>
          <a
            className="inline-flex items-center gap-1 px-1 py-2 text-sm font-semibold text-secondary transition-colors hover:text-primary"
            href="#layanan"
          >
            Lihat layanan
            <ChevronDown className="h-4 w-4" aria-hidden="true" />
          </a>
        </div>

        <div className="mt-8 flex items-center gap-2 text-on-surface-variant">
          <ShieldCheck className="h-4 w-4 text-secondary" aria-hidden="true" />
          <span className="font-mono text-[10px] tracking-[0.12em]">
            USGS &amp; OPEN-METEO
          </span>
        </div>
      </div>

      <div className="min-w-0 lg:col-span-5">
        <PipelineCard />
      </div>
    </section>
  )
}
