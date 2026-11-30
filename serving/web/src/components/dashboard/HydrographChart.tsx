import { ChartNoAxesCombined, RotateCcw, Sparkles } from 'lucide-react'
import {
  useMemo,
  useRef,
  useState,
  type MouseEvent,
  type TouchEvent,
} from 'react'
import type { DashboardData } from '../../data/mock'
import { RANGE_OPTIONS, type Horizon, type RangeHours } from '../../data/stations'
import { useMediaQuery } from '../../hooks/useMediaQuery'
import { formatWibDate, formatWibDateTime, formatWibDay } from '../../lib/datetime'
import { formatTooltipValue } from '../../lib/format'

type ChartLayout = {
  width: number
  height: number
  xStart: number
  xNow: number
  forecastX: Record<Horizon, number>
  yTop: number
  yBottom: number
  right: number
  tickLabelX: number
  labelY: number
  showUnitLabel: boolean
  compact: boolean
}

const DESKTOP_LAYOUT: ChartLayout = {
  width: 720,
  height: 340,
  xStart: 50,
  xNow: 520,
  forecastX: { 1: 560, 6: 615, 24: 690 },
  yTop: 20,
  yBottom: 280,
  right: 710,
  tickLabelX: 40,
  labelY: 318,
  showUnitLabel: true,
  compact: false,
}

const MOBILE_LAYOUT: ChartLayout = {
  width: 360,
  height: 220,
  xStart: 30,
  xNow: 260,
  forecastX: { 1: 285, 6: 315, 24: 350 },
  yTop: 15,
  yBottom: 175,
  right: 355,
  tickLabelX: 22,
  labelY: 195,
  showUnitLabel: false,
  compact: true,
}

type ChartPoint = {
  x: number
  y: number
  t: number
  value: number
  kind: 'observed' | 'forecast'
  horizon?: Horizon
}

type ChartGeometry = {
  observed: ChartPoint[]
  forecast: ChartPoint[]
  nowPoint: ChartPoint
  ticks: number[]
}

function chooseScale(values: number[]) {
  const min = Math.min(...values)
  const max = Math.max(...values)
  const padding = Math.max(0.1, (max - min) * 0.25)
  const targetMin = min - padding
  const targetMax = max + padding
  const steps = [0.05, 0.1, 0.2, 0.25, 0.5, 1]

  for (const step of steps) {
    const lo = Math.floor(targetMin / step) * step
    const hi = Math.ceil(targetMax / step) * step
    const count = Math.round((hi - lo) / step)
    if (count >= 4 && count <= 6) {
      return { lo, hi, step }
    }
  }

  const step = 0.5
  return {
    lo: Math.floor(targetMin / step) * step,
    hi: Math.ceil(targetMax / step) * step,
    step,
  }
}

function buildGeometry(data: DashboardData, layout: ChartLayout): ChartGeometry {
  const allValues = [
    ...data.observed.map((point) => point.value),
    ...data.predictions.map((point) => point.value),
  ]
  const { lo, hi, step } = chooseScale(allValues)
  const yFor = (value: number) =>
    layout.yBottom -
    ((value - lo) / (hi - lo)) * (layout.yBottom - layout.yTop)

  const ticks: number[] = []
  for (let value = hi; value >= lo - step / 2; value -= step) {
    ticks.push(Number(value.toFixed(2)))
  }

  const observed: ChartPoint[] = data.observed.map((point, index, array) => ({
    x: layout.xStart + (index / (array.length - 1)) * (layout.xNow - layout.xStart),
    y: yFor(point.value),
    t: point.t,
    value: point.value,
    kind: 'observed',
  }))

  const forecast: ChartPoint[] = data.predictions.map((point) => ({
    x: layout.forecastX[point.horizon],
    y: yFor(point.value),
    t: point.t,
    value: point.value,
    kind: 'forecast',
    horizon: point.horizon,
  }))

  return {
    observed,
    forecast,
    nowPoint: observed[observed.length - 1],
    ticks,
  }
}

function smoothPath(points: ChartPoint[]): string {
  if (points.length < 2) return ''
  let path = `M ${points[0].x.toFixed(2)} ${points[0].y.toFixed(2)}`

  for (let index = 0; index < points.length - 1; index += 1) {
    const p0 = points[index - 1] ?? points[index]
    const p1 = points[index]
    const p2 = points[index + 1]
    const p3 = points[index + 2] ?? p2
    const cp1x = p1.x + (p2.x - p0.x) / 6
    const cp1y = p1.y + (p2.y - p0.y) / 6
    const cp2x = p2.x - (p3.x - p1.x) / 6
    const cp2y = p2.y - (p3.y - p1.y) / 6
    path += ` C ${cp1x.toFixed(2)} ${cp1y.toFixed(2)}, ${cp2x.toFixed(2)} ${cp2y.toFixed(2)}, ${p2.x.toFixed(2)} ${p2.y.toFixed(2)}`
  }

  return path
}

type HydrographChartProps = {
  data: DashboardData | null
  horizon: Horizon
  rangeHours: RangeHours
  refreshing: boolean
  onRefresh: () => void
  onRangeChange: (range: RangeHours) => void
  onShowDemo: () => void
}

export function HydrographChart({
  data,
  horizon,
  rangeHours,
  refreshing,
  onRefresh,
  onRangeChange,
  onShowDemo,
}: HydrographChartProps) {
  const isDesktop = useMediaQuery('(min-width: 640px)')
  const layout = isDesktop ? DESKTOP_LAYOUT : MOBILE_LAYOUT
  const svgRef = useRef<SVGSVGElement | null>(null)
  const [activePoint, setActivePoint] = useState<ChartPoint | null>(null)

  const geometry = useMemo(() => (data ? buildGeometry(data, layout) : null), [data, layout])
  const allPoints = useMemo(
    () => (geometry ? [...geometry.observed, ...geometry.forecast] : []),
    [geometry],
  )

  function updateActivePoint(clientX: number) {
    const svg = svgRef.current
    if (!svg) return
    const rect = svg.getBoundingClientRect()
    if (rect.width === 0) return
    const x = ((clientX - rect.left) / rect.width) * layout.width

    let closest: ChartPoint | null = null
    let bestDistance = Number.POSITIVE_INFINITY
    for (const point of allPoints) {
      const distance = Math.abs(point.x - x)
      if (distance < bestDistance) {
        bestDistance = distance
        closest = point
      }
    }

    setActivePoint(bestDistance <= 18 ? closest : null)
  }

  function handleMouseMove(event: MouseEvent<SVGSVGElement>) {
    updateActivePoint(event.clientX)
  }

  function handleTouchMove(event: TouchEvent<SVGSVGElement>) {
    const touch = event.touches[0]
    if (touch) updateActivePoint(touch.clientX)
  }

  const selectedForecast = geometry?.forecast.find((point) => point.horizon === horizon)
  const bubbleWidth = layout.compact ? 78 : 88
  const bubbleX = selectedForecast
    ? Math.min(layout.right - bubbleWidth / 2, Math.max(layout.xStart + bubbleWidth / 2, selectedForecast.x))
    : 0

  return (
    <div className="card flex h-full flex-col p-3.5 sm:p-4">
      <div className="flex flex-col gap-2 border-b border-outline-variant/30 pb-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-base font-semibold tracking-tight text-primary sm:text-lg">
            Hidrograf
          </h2>
          <p className="text-xs text-on-surface-variant">
            {data
              ? `${formatWibDate(data.observed[0].t)} - ${formatWibDate(data.updatedAt)} · Observasi USGS dan prediksi LightGBM`
              : 'Observasi USGS dan prediksi LightGBM'}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3 font-mono text-[10px] text-on-surface-variant">
          <div
            aria-label="Rentang hidrograf"
            className="inline-flex rounded-[10px] bg-surface-container-low p-1"
            role="group"
          >
            {RANGE_OPTIONS.map((option) => (
              <button
                aria-pressed={rangeHours === option.value}
                className={`rounded-md px-2 py-1 text-[10px] font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-tertiary-fixed ${
                  rangeHours === option.value
                    ? 'bg-primary text-on-primary shadow-sm'
                    : 'text-on-surface-variant hover:text-primary'
                }`}
                key={option.value}
                onClick={() => onRangeChange(option.value)}
                type="button"
              >
                {option.label}
              </button>
            ))}
          </div>
          <span className="flex items-center gap-1.5">
            <span className="block h-0.5 w-4 rounded-full bg-secondary" aria-hidden="true" />
            Observasi
          </span>
          <span className="flex items-center gap-1.5">
            <span
              aria-hidden="true"
              className="block w-4 border-t-2 border-dashed border-primary-container"
            />
            Prediksi
          </span>
        </div>
      </div>

      {data && geometry ? (
        <div className="mt-3 flex flex-1 flex-col justify-between">
          <div className="relative w-full">
            <svg
              aria-label={`Hidrograf stasiun ${data.station.name}. Observasi dan prediksi H+1, H+6, dan H+24.`}
              className="h-auto w-full overflow-visible"
              onMouseLeave={() => setActivePoint(null)}
              onMouseMove={handleMouseMove}
              onTouchEnd={() => setActivePoint(null)}
              onTouchMove={handleTouchMove}
              ref={svgRef}
              role="img"
              viewBox={`0 0 ${layout.width} ${layout.height}`}
              xmlns="http://www.w3.org/2000/svg"
            >
              <g stroke="#e2e7ff" strokeWidth="1">
                {geometry.ticks.map((tick, index) => {
                  const y =
                    layout.yTop +
                    (index / Math.max(1, geometry.ticks.length - 1)) *
                      (layout.yBottom - layout.yTop)
                  return (
                    <line
                      key={tick}
                      strokeDasharray={index === geometry.ticks.length - 1 ? undefined : '3 3'}
                      x1={layout.xStart - 2}
                      x2={layout.right}
                      y1={y}
                      y2={y}
                    />
                  )
                })}
              </g>

              <g fill="#42474e" fontFamily='"JetBrains Mono Variable", monospace' fontSize="10">
                {geometry.ticks.map((tick, index) => {
                  const y =
                    layout.yTop +
                    4 +
                    (index / Math.max(1, geometry.ticks.length - 1)) *
                      (layout.yBottom - layout.yTop)
                  return (
                    <text key={tick} textAnchor="end" x={layout.tickLabelX} y={y}>
                      {tick.toFixed(1)}
                    </text>
                  )
                })}
                {layout.showUnitLabel ? (
                  <text fill="#002541" fontWeight="600" x="14" y="10">
                    ft
                  </text>
                ) : null}
              </g>

              <line
                stroke="#73777f"
                strokeDasharray="4 4"
                strokeWidth="1.2"
                x1={layout.xNow}
                x2={layout.xNow}
                y1="10"
                y2={layout.yBottom}
              />

              <path
                d={smoothPath(geometry.observed)}
                fill="none"
                stroke="#006781"
                strokeLinecap="round"
                strokeWidth="2.5"
              />

              <circle
                cx={geometry.nowPoint.x}
                cy={geometry.nowPoint.y}
                fill="#ffffff"
                r="4"
                stroke="#006781"
                strokeWidth="2.5"
              />

              <path
                d={`M ${geometry.nowPoint.x} ${geometry.nowPoint.y} ${geometry.forecast
                  .map((point) => `L ${point.x} ${point.y}`)
                  .join(' ')}`}
                fill="none"
                stroke="#0b3b60"
                strokeDasharray="5 5"
                strokeLinecap="round"
                strokeWidth="2.5"
              />

              {geometry.forecast.map((point) => {
                const selected = point.horizon === horizon
                return (
                  <g key={point.horizon}>
                    {selected ? (
                      <circle cx={point.x} cy={point.y} fill="#a2eeff" opacity="0.6" r="7" />
                    ) : null}
                    <circle
                      cx={point.x}
                      cy={point.y}
                      fill="#0b3b60"
                      r={selected ? 4.5 : 3.5}
                      stroke={selected ? '#ffffff' : 'none'}
                      strokeWidth={selected ? 1.5 : 0}
                    />
                  </g>
                )
              })}

              {selectedForecast ? (
                <g transform={`translate(${bubbleX}, ${selectedForecast.y - 30})`}>
                  <rect
                    fill="#0b3b60"
                    height="19"
                    rx="4"
                    width={bubbleWidth}
                    x={-bubbleWidth / 2}
                    y="-11"
                  />
                  <text
                    fill="#ffffff"
                    fontFamily='"JetBrains Mono Variable", monospace'
                    fontSize="10"
                    fontWeight="600"
                    textAnchor="middle"
                    x="0"
                    y="2"
                  >
                    {selectedForecast.value.toFixed(2)} ft (H+{horizon})
                  </text>
                </g>
              ) : null}

              <g
                fill="#42474e"
                fontFamily='"JetBrains Mono Variable", monospace'
                fontSize="10"
              >
                {(() => {
                  const firstT = data.observed[0].t
                  const lastT = data.updatedAt.getTime()
                  const middleT = firstT + (lastT - firstT) / 2
                  return (
                    <>
                      <text textAnchor="start" x={layout.xStart} y={layout.labelY}>
                        {formatWibDay(firstT)}
                      </text>
                      <text textAnchor="middle" x={(layout.xStart + layout.xNow) / 2} y={layout.labelY}>
                        {formatWibDay(middleT)}
                      </text>
                      <text
                        fill="#002541"
                        fontWeight="600"
                        textAnchor="middle"
                        x={layout.xNow}
                        y={layout.labelY}
                      >
                        Sekarang
                      </text>
                      {!layout.compact ? (
                        <>
                          <text textAnchor="middle" x={layout.forecastX[1]} y={layout.labelY}>
                            +1h
                          </text>
                          <text textAnchor="middle" x={layout.forecastX[6]} y={layout.labelY}>
                            +6h
                          </text>
                        </>
                      ) : null}
                      <text textAnchor="end" x={layout.right} y={layout.labelY}>
                        +24h
                      </text>
                    </>
                  )
                })()}
              </g>

              {activePoint ? (
                <g>
                  <line
                    stroke="#73777f"
                    strokeDasharray="3 3"
                    strokeWidth="1"
                    x1={activePoint.x}
                    x2={activePoint.x}
                    y1="10"
                    y2={layout.yBottom}
                  />
                  <circle
                    cx={activePoint.x}
                    cy={activePoint.y}
                    fill={activePoint.kind === 'observed' ? '#006781' : '#0b3b60'}
                    r="4"
                    stroke="#ffffff"
                    strokeWidth="1.5"
                  />
                </g>
              ) : null}
            </svg>

            {activePoint ? (
              <div
                className="pointer-events-none absolute z-20 -translate-x-1/2 -translate-y-full rounded-lg bg-primary px-2.5 py-2 text-[10px] leading-4 text-on-primary shadow-lg"
                style={{
                  left: `${Math.min(
                    layout.compact ? 72 : 86,
                    Math.max(layout.compact ? 28 : 14, (activePoint.x / layout.width) * 100),
                  )}%`,
                  top: `${Math.max(24, (activePoint.y / layout.height) * 100)}%`,
                }}
              >
                <span className="block font-semibold">
                  {activePoint.kind === 'observed'
                    ? 'Observasi'
                    : `Prediksi H+${activePoint.horizon}`}
                </span>
                <span className="block whitespace-nowrap text-primary-fixed">
                  {formatWibDateTime(activePoint.t)}
                </span>
                <span className="block font-mono">
                  {formatTooltipValue(activePoint.value)}
                </span>
              </div>
            ) : null}
          </div>

          <div className="mt-2 flex flex-col gap-1 border-t border-outline-variant/20 pt-2 text-[10px] text-on-surface-variant sm:flex-row sm:items-center sm:justify-between">
            <span>Nilai dalam ft; konversi meter tersedia di tooltip.</span>
            <span className="font-mono text-[10px] text-secondary">
              Sensor USGS: Stage #00065
            </span>
          </div>
        </div>
      ) : (
        <div className="relative mt-3 flex min-h-[300px] flex-1 flex-col justify-between overflow-hidden rounded-lg bg-surface-container-low/40 p-3 sm:p-4">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-x-4 bottom-10 top-4 flex flex-col justify-between opacity-30"
          >
            <div className="h-px w-full bg-outline" />
            <div className="h-px w-full bg-outline" />
            <div className="h-px w-full bg-outline" />
            <div className="h-px w-full bg-outline" />
          </div>

          <div className="relative z-10 font-mono text-[10px] uppercase tracking-wider text-outline">
            Ketinggian air (ft)
          </div>

          <div className="relative z-10 mx-auto my-auto flex max-w-md flex-col items-center px-4 py-4 text-center">
            <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-full bg-surface-container-high/60 text-secondary">
              <ChartNoAxesCombined className="h-5 w-5" aria-hidden="true" />
            </div>
            <h3 className="text-sm font-semibold text-primary">Data belum tersedia</h3>
            <p className="mt-1 text-xs leading-5 text-on-surface-variant">
              Pipeline harian belum menghasilkan data untuk stasiun ini. Grafik akan
              terisi otomatis setelah data tersedia.
            </p>
            <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
              <button
                className="btn-secondary px-3 py-1.5 text-xs"
                disabled={refreshing}
                onClick={onRefresh}
                type="button"
              >
                <RotateCcw
                  className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`}
                  aria-hidden="true"
                />
                Muat ulang
              </button>
              <button className="btn-ghost px-2 py-1.5 text-xs" onClick={onShowDemo} type="button">
                <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                Tampilkan data contoh
              </button>
            </div>
          </div>

          <div className="relative z-10 flex items-center justify-between font-mono text-[10px] text-outline">
            <span>72 jam lalu</span>
            <span className="font-medium text-on-surface-variant">Sekarang</span>
            <span>+24 jam</span>
          </div>
        </div>
      )}
    </div>
  )
}
