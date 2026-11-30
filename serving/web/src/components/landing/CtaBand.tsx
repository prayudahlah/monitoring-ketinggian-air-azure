import { Link } from 'react-router-dom'

export function CtaBand() {
  return (
    <section className="py-6 sm:py-10">
      <div className="relative overflow-hidden rounded-2xl bg-primary-container px-6 py-12 text-center text-on-primary shadow-card sm:px-12">
        <div className="relative mx-auto flex max-w-[640px] flex-col items-center">
          <h2 className="text-[28px] font-bold leading-tight tracking-[-0.02em] sm:text-4xl">
            Siap melihat kondisi tiga stasiun?
          </h2>
          <p className="mt-3 text-base leading-6 text-primary-fixed">
            Buka dashboard untuk melihat observasi dan prediksi terbaru.
          </p>
          <Link
            className="mt-6 inline-flex items-center justify-center rounded-[10px] bg-surface-container-lowest px-6 py-3 text-sm font-semibold text-primary shadow-sm transition-colors hover:bg-surface-container-low"
            to="/dashboard"
          >
            Buka Dashboard
          </Link>
        </div>
      </div>
    </section>
  )
}
