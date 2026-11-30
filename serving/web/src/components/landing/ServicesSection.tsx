import { Activity, Gauge, TrendingUp } from 'lucide-react'

const SERVICES = [
  {
    title: 'Pemantauan',
    description:
      'Ketinggian air dan debit dari USGS, diolah menjadi agregasi per jam.',
    footer: 'Resolusi 1 Jam Temporal',
    Icon: Activity,
  },
  {
    title: 'Prediksi',
    description:
      'Model LightGBM memprediksi gage height H+1, H+6, dan H+24 untuk setiap stasiun.',
    footer: 'Multi-Horizon Forecasting',
    Icon: TrendingUp,
  },
  {
    title: 'Evaluasi',
    description:
      'MAE, RMSE, bias, NSE, dan KGE dibandingkan dengan baseline persistence.',
    footer: 'Tolok Ukur Hidrologis',
    Icon: Gauge,
  },
]

const SOURCES = ['USGS Water Data', 'Open-Meteo Archive']

export function ServicesSection() {
  return (
    <section className="py-14 sm:py-16" id="layanan">
      <div className="mb-8 max-w-[760px]">
        <h2 className="text-[30px] font-bold leading-tight tracking-[-0.02em] text-primary sm:text-4xl">
          Pemantauan, Prediksi, dan Evaluasi
        </h2>
        <p className="mt-3 max-w-[640px] text-base leading-6 text-on-surface-variant">
          Satu alur data dari sumber publik sampai prediksi per stasiun.
        </p>
      </div>

      <div className="mb-4 grid grid-cols-1 gap-4 md:grid-cols-3">
        {SERVICES.map(({ title, description, footer, Icon }) => (
          <article className="card card-hover flex flex-col justify-between p-6" key={title}>
            <div>
              <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-lg bg-surface-container-low text-secondary">
                <Icon className="h-5 w-5" aria-hidden="true" />
              </div>
              <h3 className="text-xl font-semibold leading-7 text-primary">{title}</h3>
              <p className="mt-2 text-sm leading-5 text-on-surface-variant">{description}</p>
            </div>
            <div className="mt-5 border-t border-outline-variant/30 pt-4">
              <span className="font-mono text-[11px] font-medium text-secondary">{footer}</span>
            </div>
          </article>
        ))}
      </div>

      <div className="card flex flex-col items-start justify-between gap-3 p-4 sm:flex-row sm:items-center">
        <span className="mono-label shrink-0 font-semibold uppercase">Sumber Data:</span>
        <div className="flex flex-wrap items-center gap-1.5">
          {SOURCES.map((source) => (
            <span
              className="rounded bg-surface-container px-2.5 py-1 font-mono text-[11px] text-on-surface"
              key={source}
            >
              {source}
            </span>
          ))}
        </div>
      </div>
    </section>
  )
}
