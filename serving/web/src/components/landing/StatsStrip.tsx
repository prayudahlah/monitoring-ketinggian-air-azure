const STATS = [
  { value: '3', label: 'Unit', description: '3 stasiun USGS', accent: false },
  { value: '9', label: 'Model', description: '9 model LightGBM', accent: false },
  { value: '48', label: 'Variabel', description: '48 fitur', accent: false },
  { value: '1–24', label: 'Jam', description: '1–24 jam horizon', accent: true },
]

export function StatsStrip() {
  return (
    <section className="pb-8">
      <div className="card grid grid-cols-2 gap-6 p-6 sm:p-7 md:grid-cols-4">
        {STATS.map((stat) => (
          <div className="min-w-0" key={stat.label}>
            <div className="flex items-baseline gap-1.5">
              <span
                className={`font-mono text-[28px] font-semibold leading-none tracking-[-0.04em] ${
                  stat.accent ? 'text-secondary' : 'text-primary'
                }`}
              >
                {stat.value}
              </span>
              <span className="text-[10px] font-bold uppercase tracking-wider text-on-surface-variant">
                {stat.label}
              </span>
            </div>
            <p className="mt-2 text-sm text-on-surface-variant">{stat.description}</p>
          </div>
        ))}
      </div>
    </section>
  )
}
