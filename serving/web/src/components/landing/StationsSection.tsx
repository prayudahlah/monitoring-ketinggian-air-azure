import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import { STATIONS } from '../../data/stations'

export function StationsSection() {
  return (
    <section className="py-14 sm:py-16" id="stasiun">
      <div className="mb-8 max-w-[760px]">
        <h2 className="text-[30px] font-bold leading-tight tracking-[-0.02em] text-primary sm:text-4xl">
          Tiga Stasiun Pemantauan
        </h2>
        <p className="mt-3 max-w-[640px] text-base leading-6 text-on-surface-variant">
          Stasiun USGS di California yang menjadi fokus penelitian.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {STATIONS.map((station) => (
          <article className="card card-hover flex flex-col justify-between p-6" key={station.id}>
            <div>
              <span className="font-mono text-[10px] uppercase tracking-wider text-on-surface-variant">
                USGS Streamgage
              </span>
              <h3 className="mt-2 text-xl font-semibold leading-7 text-primary">
                {station.name}
              </h3>

              <dl className="mt-5 space-y-2">
                <div className="flex items-center justify-between gap-3">
                  <dt className="text-xs text-on-surface-variant">Site ID</dt>
                  <dd className="font-mono text-[11px] font-semibold text-primary">
                    {station.id}
                  </dd>
                </div>
                <div className="flex items-center justify-between gap-3">
                  <dt className="text-xs text-on-surface-variant">Koordinat</dt>
                  <dd className="text-right font-mono text-[10px] text-on-surface-variant">
                    {station.coordinateLabel}
                  </dd>
                </div>
              </dl>
            </div>

            <div className="mt-5 border-t border-outline-variant/30 pt-4">
              <Link
                className="inline-flex items-center gap-1.5 text-sm font-semibold text-secondary transition-colors hover:text-primary"
                to={`/dashboard?station=${station.id}`}
              >
                Lihat di dashboard
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            </div>
          </article>
        ))}
      </div>
    </section>
  )
}
