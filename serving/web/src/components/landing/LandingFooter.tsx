const PLATFORM_ITEMS = [
  'Azure Data Lake Storage Gen2',
  'Azure Data Factory',
  'Azure Synapse',
  'Azure ML',
  'Container Apps',
]

export function LandingFooter() {
  return (
    <footer className="mt-10 border-t border-outline-variant/70 bg-surface-container-lowest">
      <div className="mx-auto max-w-[1200px] px-4 py-10 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-8 md:grid-cols-3">
          <div>
            <span className="text-sm font-bold text-primary">Prediksi Ketinggian Air Sungai</span>
            <p className="mt-2 max-w-[320px] text-sm leading-5 text-on-surface-variant">
              Sistem telemetri dan observasi hidrologi presisi untuk tiga stasiun USGS
              di California.
            </p>
          </div>

          <div>
            <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-primary">
              Sumber Data
            </span>
            <ul className="mt-2 space-y-1 text-sm text-on-surface-variant">
              <li>USGS Water Data</li>
              <li>Open-Meteo</li>
            </ul>
          </div>

          <div>
            <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-primary">
              Platform
            </span>
            <ul className="mt-2 space-y-1 text-sm text-on-surface-variant">
              {PLATFORM_ITEMS.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
        </div>

        <div className="mt-8 flex flex-col items-start justify-between gap-3 border-t border-outline-variant/40 pt-5 text-xs text-on-surface-variant sm:flex-row sm:items-center">
          <p>Prototipe penelitian. Bukan sistem peringatan banjir resmi.</p>
          <p className="font-mono text-[10px]">
            © 2026 · Kelompok 1 Teknologi Cloud untuk Big Data dan Data Analitik
          </p>
        </div>
      </div>
    </footer>
  )
}
