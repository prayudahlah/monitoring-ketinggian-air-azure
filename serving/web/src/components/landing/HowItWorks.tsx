const STEPS = [
  {
    title: 'Ingest',
    description: 'USGS dan Open-Meteo ditulis ke Bronze.',
    platform: 'Azure Data Factory',
  },
  {
    title: 'Bersihkan',
    description: 'Silver membersihkan, memvalidasi, dan mengarantina data bermasalah.',
    platform: 'Azure Synapse Spark',
  },
  {
    title: 'Susun fitur',
    description: 'Gold membentuk grid per jam, 48 fitur, dan target H+1/6/24.',
    platform: 'Feature Engineering',
  },
  {
    title: 'Prediksi',
    description: 'LightGBM menghasilkan prediksi yang disajikan di dashboard.',
    platform: 'Azure ML & WebApp',
  },
]

export function HowItWorks() {
  return (
    <section className="py-14 sm:py-16" id="cara-kerja">
      <div className="mb-8 max-w-[760px]">
        <h2 className="text-[30px] font-bold leading-tight tracking-[-0.02em] text-primary sm:text-4xl">
          Cara kerja
        </h2>
        <p className="mt-3 max-w-[640px] text-base leading-6 text-on-surface-variant">
          Alur terstruktur dari ekstraksi data mentah hingga prediksi operasional.
        </p>
      </div>

      <div className="relative grid grid-cols-1 gap-6 md:grid-cols-4">
        <div
          aria-hidden="true"
          className="absolute bottom-6 left-5 top-6 w-px bg-surface-container-high md:hidden"
        />
        <div
          aria-hidden="true"
          className="absolute left-[12%] right-[12%] top-5 hidden h-px bg-surface-container-high md:block"
        />

        {STEPS.map((step, index) => {
          const isLast = index === STEPS.length - 1
          return (
            <div className="relative z-10 flex gap-4 md:block" key={step.title}>
              <div
                className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full font-mono text-sm font-bold text-on-primary shadow-sm ${
                  isLast ? 'bg-secondary' : 'bg-primary'
                }`}
              >
                {index + 1}
              </div>
              <div className="min-w-0 md:mt-6">
                <h3 className="text-base font-semibold text-primary">{step.title}</h3>
                <p className="mt-1 text-sm leading-5 text-on-surface-variant">
                  {step.description}
                </p>
                <span className="mt-2 block font-mono text-[10px] text-secondary">
                  {step.platform}
                </span>
              </div>
            </div>
          )
        })}
      </div>
    </section>
  )
}
