import { Gauge, Sparkles, TrendingUp, Waves } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { DashboardHeader } from '../components/dashboard/DashboardHeader'
import { DashboardTopBar } from '../components/dashboard/DashboardTopBar'
import { HydrographChart } from '../components/dashboard/HydrographChart'
import { KpiCard } from '../components/dashboard/KpiCard'
import { MetricsCard } from '../components/dashboard/MetricsCard'
import { ModelInfoCard } from '../components/dashboard/ModelInfoCard'
import { PredictionSummary } from '../components/dashboard/PredictionSummary'
import { buildDashboardData } from '../data/mock'
import { getStation, type Horizon } from '../data/stations'
import { useDashboardParams } from '../hooks/useDashboardParams'
import { DEMO_NOW, HOUR_MS, formatTargetLabel, formatWibDateTime, formatWibTime } from '../lib/datetime'
import { formatSigned } from '../lib/format'

export default function DashboardPage() {
  const {
    stationId,
    horizon,
    demo,
    setStationId,
    setHorizon,
    setDemo,
  } = useDashboardParams()

  const station = getStation(stationId)
  const data = useMemo(
    () => (demo ? buildDashboardData(station, horizon) : null),
    [demo, horizon, station],
  )

  const [refreshing, setRefreshing] = useState(false)
  const [message, setMessage] = useState('')
  const timers = useRef<number[]>([])

  useEffect(() => {
    return () => {
      timers.current.forEach((timer) => window.clearTimeout(timer))
    }
  }, [])

  function flashMessage(nextMessage: string, duration = 2800) {
    setMessage(nextMessage)
    const timer = window.setTimeout(() => setMessage(''), duration)
    timers.current.push(timer)
  }

  function handleRefresh() {
    if (refreshing) return
    setRefreshing(true)
    setMessage('')

    const timer = window.setTimeout(() => {
      setRefreshing(false)
      flashMessage(
        demo
          ? 'Data contoh dimuat ulang.'
          : 'Belum ada data baru. Pipeline harian belum berjalan.',
      )
    }, 600)
    timers.current.push(timer)
  }

  function handleToggleDemo() {
    const nextDemo = !demo
    setDemo(nextDemo)
    flashMessage(
      nextDemo ? 'Mode data contoh aktif.' : 'Mode data contoh dimatikan.',
    )
  }

  function handleShowDemo() {
    setDemo(true)
    flashMessage('Mode data contoh aktif.')
  }

  function handleStationChange(nextStationId: string) {
    setStationId(nextStationId)
    setMessage('')
  }

  function handleHorizonChange(nextHorizon: Horizon) {
    setHorizon(nextHorizon)
    setMessage('')
  }

  const prediction = data?.predictions.find((item) => item.horizon === horizon)
  const targetTime = formatTargetLabel(
    new Date(DEMO_NOW.getTime() + horizon * HOUR_MS),
  )
  const lastUpdated = data ? formatWibDateTime(data.updatedAt) : '—'
  const modelName = `hydrology-${station.id}-h${horizon}`

  return (
    <div className="min-h-screen bg-surface">
      <DashboardTopBar />

      <main className="mx-auto max-w-[1200px] px-4 py-4 sm:px-6 lg:px-8 lg:py-6">
        <DashboardHeader
          demo={demo}
          horizon={horizon}
          lastUpdated={lastUpdated}
          message={message}
          onHorizonChange={handleHorizonChange}
          onRefresh={handleRefresh}
          onStationChange={handleStationChange}
          onToggleDemo={handleToggleDemo}
          refreshing={refreshing}
          station={station}
        />

        <section
          aria-label="Ringkasan kondisi stasiun"
          className="mt-3 grid grid-cols-2 gap-3 lg:grid-cols-4"
        >
          <KpiCard
            caption={
              data
                ? `Observasi terakhir · ${formatWibTime(data.updatedAt)}`
                : 'Observasi terakhir'
            }
            chip={data ? `${formatSigned(data.change6h)} / 6 jam` : undefined}
            icon={Waves}
            label="Ketinggian air"
            unit="ft"
            value={data ? data.currentStage.toFixed(2) : '—'}
          />
          <KpiCard
            caption="Terhadap 24 jam lalu"
            icon={TrendingUp}
            label="Perubahan 24 jam"
            unit="ft"
            value={
              data
                ? `${data.change24h > 0 ? '+' : ''}${data.change24h.toFixed(2)}`
                : '—'
            }
          />
          <KpiCard
            accent
            caption={`Target ${targetTime}`}
            icon={Sparkles}
            label={`Prediksi H+${horizon}`}
            unit="ft"
            value={prediction ? prediction.value.toFixed(2) : '—'}
          />
          <KpiCard
            caption="USGS parameter 00060"
            icon={Gauge}
            label="Debit terakhir"
            unit="cfs"
            value={data ? data.discharge.toLocaleString('id-ID') : '—'}
          />
        </section>

        <div className="mt-3 grid grid-cols-1 items-stretch gap-3 lg:grid-cols-12">
          <div className="min-w-0 lg:col-span-8">
            <HydrographChart
              data={data}
              horizon={horizon}
              onRefresh={handleRefresh}
              onShowDemo={handleShowDemo}
              refreshing={refreshing}
            />
          </div>

          <div className="flex min-w-0 flex-col gap-3 lg:col-span-4">
            <PredictionSummary horizon={horizon} predictions={data?.predictions ?? null} />
            <MetricsCard demo={demo} metrics={data?.metrics ?? null} />
            <ModelInfoCard fallbackName={modelName} model={data?.model ?? null} />
          </div>
        </div>

        <footer className="mt-4 flex flex-col gap-2 border-t border-outline-variant/40 pt-3 text-[11px] leading-5 text-on-surface-variant sm:flex-row sm:items-center sm:justify-between">
          <p className="max-w-3xl">
            Sumber: USGS Water Data dan Open-Meteo. Waktu ditampilkan dalam WIB; data
            asli UTC. Prototipe penelitian, bukan sistem peringatan banjir resmi.
          </p>
          <p className="shrink-0 font-mono text-[10px]">© 2026</p>
        </footer>
      </main>
    </div>
  )
}
