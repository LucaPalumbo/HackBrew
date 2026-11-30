<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  Chart,
  LineController,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip,
  type ChartOptions,
} from 'chart.js'
import { clipCurve, curvePoints, type CurvePoint } from './chartCurve'
import {
  exactMeasurement,
  measurementValue,
  measurements,
  type MeasurementKey,
} from './measurements'
import NavigationIcon from './NavigationIcon.vue'
import type { Reading } from './readings'

Chart.register(LineController, LineElement, LinearScale, PointElement, Tooltip)

const props = defineProps<{
  readings: Reading[]
  bounds?: [number, number]
  range?: [number, number]
  following?: boolean
  concluded?: boolean
  overviewLabel?: string
}>()
const emit = defineEmits<{
  range: [start: number, end: number]
  preset: [hours: number | null]
  live: []
  raw: [event: MouseEvent]
}>()
const canvas = ref<HTMLCanvasElement>()
const overview = ref<SVGSVGElement>()
const overviewWidth = ref(0)
let observer: ResizeObserver | undefined
const plot = ref<HTMLElement>()
const interaction = ref('select')
const selection = ref<{ left: number; width: number } | null>(null)
const tooltipReading = ref<Reading | null>(null)
let chart: Chart<'line', CurvePoint[]> | undefined
const colors: Record<MeasurementKey, string> = {
  temperature: '#e49244',
  specific_gravity: '#28a9a1',
  battery: '#a78bfa',
  gravity_velocity: '#f27a98',
  accel_x: '#579fed',
  accel_y: '#b8ad42',
  accel_z: '#ca80c5',
}
const metricLabels: Record<MeasurementKey, string> = {
  temperature: 'Temperatura',
  specific_gravity: 'Densità',
  battery: 'Batteria',
  gravity_velocity: 'Velocità',
  accel_x: 'Accelerometro X',
  accel_y: 'Accelerometro Y',
  accel_z: 'Accelerometro Z',
}
const allMetrics = measurements.map((metric) => metric.key)
const metrics = ref<MeasurementKey[]>(['temperature', 'specific_gravity'])
const sampleCurves = computed(
  () =>
    new Map(
      measurements.map((metric) => [
        metric.key,
        curvePoints(props.readings, metric),
      ]),
    ),
)
const units = {
  temperature: '°C',
  density: 'SG',
  battery: '%',
  velocity: 'punti SG/giorno',
  acceleration: 'accel.*',
}
const first = computed(
  () => props.bounds?.[0] ?? props.readings[0]?.timestamp ?? 0,
)
const last = computed(
  () => props.bounds?.[1] ?? props.readings.at(-1)?.timestamp ?? first.value,
)
const from = computed(() => props.range?.[0] ?? first.value)
const to = computed(() => props.range?.[1] ?? last.value)
const duration = computed(() => Math.max(last.value - first.value, 0.001))
const minimumSpan = computed(() => Math.min(60, duration.value))
const left = computed(() => ((from.value - first.value) / duration.value) * 100)
const right = computed(() => ((to.value - first.value) / duration.value) * 100)
const handlesOverlap = computed(() => {
  const width = overviewWidth.value
  const handle = (percent: number) =>
    Math.max(13, Math.min(width - 13, (width * percent) / 100))
  return width > 0 && handle(right.value) - handle(left.value) < 26
})
const densityPath = computed(() => {
  let low = Infinity
  let high = -Infinity
  for (const reading of props.readings) {
    low = Math.min(low, reading.specific_gravity)
    high = Math.max(high, reading.specific_gravity)
  }
  return props.readings
    .map(
      (reading, index) =>
        `${index ? 'L' : 'M'}${((reading.timestamp - first.value) / duration.value) * 1000},${high === low ? 32 : 54 - ((reading.specific_gravity - low) / (high - low)) * 46}`,
    )
    .join(' ')
})
const dates = new Intl.DateTimeFormat('it-IT', {
  day: 'numeric',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
})
function timestamp(value: number) {
  return dates.format(new Date(value * 1000))
}
const windowLabel = computed(
  () => `${timestamp(from.value)} — ${timestamp(to.value)}`,
)
const visibleCount = computed(
  () =>
    props.readings.filter(
      (reading) =>
        reading.timestamp >= from.value && reading.timestamp <= to.value,
    ).length,
)
const activeMeasurements = computed(() =>
  metrics.value.map((key) =>
    measurements.find((metric) => metric.key === key)!,
  ),
)
function toggle(metric: MeasurementKey) {
  if (metrics.value.includes(metric)) {
    if (metrics.value.length > 1)
      metrics.value = metrics.value.filter((item) => item !== metric)
  } else metrics.value = [...metrics.value, metric]
}
function setWindow(start: number, end: number) {
  if (!props.bounds) return
  const width = Math.min(
    duration.value,
    Math.max(minimumSpan.value, end - start),
  )
  const left = Math.max(first.value, Math.min(start, last.value - width))
  emit('range', left, left + width)
}
function tooltipValue(reading: Reading, metric: (typeof measurements)[number]) {
  const unit =
    measurementValue(reading, metric.key) === null ? '' : ` ${metric.unit}`
  return exactMeasurement(reading, metric.key) + unit
}
function draw() {
  if (!canvas.value || !props.readings.length) return
  const scales: NonNullable<ChartOptions<'line'>['scales']> = {
    x: {
      type: 'linear',
      min: (from.value === to.value ? from.value - 1 : from.value) * 1000,
      max: (from.value === to.value ? to.value + 1 : to.value) * 1000,
      grid: { display: false },
      ticks: {
        maxTicksLimit: 6,
        maxRotation: 0,
        color: '#89959d',
        callback: (value) => timestamp(Number(value) / 1000),
      },
    },
  }
  const datasets = activeMeasurements.value.map((metric) => ({
    label: metricLabels[metric.key],
    data: clipCurve(sampleCurves.value.get(metric.key)!, [
      from.value,
      to.value,
    ]),
    yAxisID: metric.scale,
    borderColor: colors[metric.key],
    borderWidth:
      metric.scale === 'temperature' || metric.scale === 'density' ? 2.3 : 1.5,
    pointRadius: (point: { raw: unknown; dataset: { data: unknown[] } }) =>
      point.dataset.data.length === 1 && !(point.raw as CurvePoint).context
        ? 2.5
        : 0,
    pointHitRadius: 12,
    tension: 0.35,
    cubicInterpolationMode: 'monotone' as const,
    spanGaps: true,
    clip: 0,
  }))
  const groups = [
    ...new Set(activeMeasurements.value.map((metric) => metric.scale)),
  ]
  for (const [index, group] of groups.entries()) {
    let low = Infinity
    let high = -Infinity
    for (const dataset of datasets) {
      if (dataset.yAxisID !== group) continue
      for (const { y } of dataset.data) {
        low = Math.min(low, y)
        high = Math.max(high, y)
      }
    }
    const color = datasets.find(
      (dataset) => dataset.yAxisID === group,
    )!.borderColor
    const padding = Math.max(
      (high - low) * 0.15,
      group === 'density' ? 0.0003 : group === 'temperature' ? 0.1 : 0.01,
    )
    scales[group] = {
      type: 'linear',
      position: index % 2 ? 'right' : 'left',
      min: Number.isFinite(low) ? low - padding : undefined,
      max: Number.isFinite(high) ? high + padding : undefined,
      title: { display: true, text: units[group], color },
      grid: { drawOnChartArea: index === 0, color: '#e9eceb' },
      ticks: {
        maxTicksLimit: 6,
        color,
        callback: (value) =>
          Number(value).toFixed(
            group === 'density' ? 3 : group === 'temperature' ? 1 : 2,
          ),
      },
    }
  }
  if (chart) {
    tooltipReading.value = null
    chart.data.datasets = datasets
    chart.options.scales = scales
    chart.update('none')
    return
  }
  chart = new Chart(canvas.value, {
    type: 'line',
    data: { datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      parsing: false,
      scales,
      interaction: { mode: 'nearest', intersect: false },
      plugins: {
        tooltip: {
          filter: (item) => !(item.raw as CurvePoint).context,
          external: ({ tooltip }) => {
            const point = tooltip.dataPoints[0]?.raw as CurvePoint | undefined
            tooltipReading.value =
              tooltip.opacity > 0 ? (point?.reading ?? null) : null
          },
          callbacks: {
            title: (items) => timestamp(items[0]!.parsed.x! / 1000),
            label: () => '',
            afterBody: (items) => {
              const reading = (items[0]?.raw as CurvePoint | undefined)?.reading
              if (!reading) return []
              return activeMeasurements.value.map(
                (metric) =>
                  `${metricLabels[metric.key]}: ${tooltipValue(reading, metric)}`,
              )
            },
          },
        },
      },
    },
  })
}
let brush: {
  kind: string
  x: number
  from: number
  to: number
  width: number
} | null = null
function startBrush(event: PointerEvent, kind: string) {
  if (event.button !== 0) return
  event.preventDefault()
  ;(event.currentTarget as Element).setPointerCapture(event.pointerId)
  brush = {
    kind,
    x: event.clientX,
    from: from.value,
    to: to.value,
    width: overview.value!.getBoundingClientRect().width,
  }
}
function moveBrush(event: PointerEvent) {
  if (!brush) return
  const shift = ((event.clientX - brush.x) / brush.width) * duration.value
  if (brush.kind === 'from')
    setWindow(
      Math.min(brush.from + shift, brush.to - minimumSpan.value),
      brush.to,
    )
  else if (brush.kind === 'to')
    setWindow(
      brush.from,
      Math.max(brush.to + shift, brush.from + minimumSpan.value),
    )
  else {
    const delta = Math.max(
      first.value - brush.from,
      Math.min(shift, last.value - brush.to),
    )
    setWindow(brush.from + delta, brush.to + delta)
  }
}
function endBrush() {
  brush = null
}
function keyBrush(event: KeyboardEvent, kind: string) {
  const shifts: Record<string, number> = {
    ArrowLeft: -0.01,
    ArrowDown: -0.01,
    ArrowRight: 0.01,
    ArrowUp: 0.01,
    PageDown: -0.1,
    PageUp: 0.1,
  }
  if (!(event.key in shifts) && event.key !== 'Home' && event.key !== 'End')
    return
  event.preventDefault()
  event.stopPropagation()
  const shift =
    duration.value *
    (event.key === 'Home' ? -1 : event.key === 'End' ? 1 : shifts[event.key]!)
  if (kind === 'from')
    setWindow(
      Math.min(from.value + shift, to.value - minimumSpan.value),
      to.value,
    )
  else if (kind === 'to')
    setWindow(
      from.value,
      Math.max(to.value + shift, from.value + minimumSpan.value),
    )
  else {
    const delta = Math.max(
      first.value - from.value,
      Math.min(shift, last.value - to.value),
    )
    setWindow(from.value + delta, to.value + delta)
  }
}
function wheel(event: WheelEvent) {
  if (!chart || !props.bounds) return
  const area = chart.chartArea
  const ratio = Math.max(
    0,
    Math.min(
      1,
      (event.clientX - canvas.value!.getBoundingClientRect().left - area.left) /
        area.width,
    ),
  )
  const span = to.value - from.value,
    factor = event.deltaY > 0 ? 1.18 : 0.82
  const newSpan = Math.max(
    minimumSpan.value,
    Math.min(duration.value, span * factor),
  )
  const anchor = from.value + ratio * span
  const nextFrom = Math.max(
    first.value,
    Math.min(last.value - newSpan, anchor - ratio * newSpan),
  )
  setWindow(nextFrom, nextFrom + newSpan)
}
let drag: { x: number; from: number; to: number } | null = null
const pointers = new Map<number, number>()
let pinch: { distance: number; from: number; to: number } | null = null
function startPlot(event: PointerEvent) {
  if (event.button !== 0 || !chart || !props.bounds) return
  ;(event.currentTarget as HTMLElement).setPointerCapture(event.pointerId)
  pointers.set(event.pointerId, event.clientX)
  if (pointers.size === 2) {
    const positions = [...pointers.values()]
    pinch = {
      distance: Math.abs(positions[0]! - positions[1]!),
      from: from.value,
      to: to.value,
    }
    selection.value = null
    return
  }
  drag = { x: event.clientX, from: from.value, to: to.value }
}
function movePlot(event: PointerEvent) {
  if (!pointers.has(event.pointerId) || !drag || !chart) return
  pointers.set(event.pointerId, event.clientX)
  const width = chart.chartArea.width
  if (pinch && pointers.size === 2) {
    const positions = [...pointers.values()]
    const span = Math.max(
      minimumSpan.value,
      Math.min(
        duration.value,
        ((pinch.to - pinch.from) * pinch.distance) /
          Math.max(10, Math.abs(positions[0]! - positions[1]!)),
      ),
    )
    const nextFrom = Math.max(
      first.value,
      Math.min(last.value - span, (pinch.from + pinch.to - span) / 2),
    )
    setWindow(nextFrom, nextFrom + span)
    return
  }
  if (interaction.value === 'pan' || event.pointerType === 'touch') {
    const shift = (-(event.clientX - drag.x) / width) * (drag.to - drag.from)
    const delta = Math.max(
      first.value - drag.from,
      Math.min(shift, last.value - drag.to),
    )
    setWindow(drag.from + delta, drag.to + delta)
  } else {
    const rect = plot.value!.getBoundingClientRect()
    selection.value = {
      left: Math.min(drag.x, event.clientX) - rect.left,
      width: Math.abs(event.clientX - drag.x),
    }
  }
}
function endPlot(event: PointerEvent) {
  if (drag && !pinch && selection.value && selection.value.width > 8 && chart) {
    const rect = canvas.value!.getBoundingClientRect(),
      area = chart.chartArea
    const ratio = (x: number) =>
      Math.max(0, Math.min(1, (x - rect.left - area.left) / area.width))
    const a = drag.from + ratio(drag.x) * (drag.to - drag.from)
    const b = drag.from + ratio(event.clientX) * (drag.to - drag.from)
    setWindow(Math.min(a, b), Math.max(a, b))
  }
  pointers.delete(event.pointerId)
  drag = null
  pinch = null
  selection.value = null
}
function cancelPlot() {
  pointers.clear()
  drag = null
  pinch = null
  selection.value = null
}
watch(() => [props.readings, props.range, metrics.value], draw, {
  flush: 'post',
})
onMounted(() => {
  draw()
  if (overview.value) {
    observer = new ResizeObserver(([entry]) => {
      overviewWidth.value = entry?.contentRect.width ?? 0
    })
    observer.observe(overview.value)
  }
})
onBeforeUnmount(() => {
  observer?.disconnect()
  chart?.destroy()
})
</script>
<template>
  <section class="p-chart-panel" aria-label="Grafico delle misure">
    <div class="p-chart-title">
      <div>
        <span class="p-overline">L’EVOLUZIONE DELLA BIRRA</span>
        <h2>Andamento</h2>
      </div>
      <span
        v-if="bounds"
        class="p-live-label"
        role="status"
        :class="{ 'p-paused': !following || concluded }"
        ><span class="p-dot" />{{
          concluded
            ? 'Fermentazione conclusa'
            : following
              ? 'Live'
              : 'Esplorazione'
        }}</span
      >
    </div>
    <div v-if="bounds" class="p-chart-toolbar">
      <div class="p-segmented">
        <button
          v-for="hours in [1, 6, 24, null]"
          :key="String(hours)"
          @click="emit('preset', hours)"
        >
          {{ hours ? `${hours}h` : 'Tutto' }}
        </button>
      </div>
      <button
        v-if="!following && !concluded"
        class="p-live-button"
        @click="emit('live')"
      >
        Torna al live <NavigationIcon name="arrow" /></button
      ><span class="p-chart-window" aria-label="Intervallo visualizzato">{{
        windowLabel
      }}</span>
    </div>
    <div v-if="bounds" class="p-overview-label">
      <span>{{ overviewLabel ?? 'Densità · intera fermentazione' }}</span>
      ><span>Trascina la finestra o i bordi</span>
    </div>
    <div
      v-if="bounds"
      class="p-brush"
      :class="{ 'p-brush-overlap': handlesOverlap }"
    >
      <svg
        ref="overview"
        class="p-overview"
        viewBox="0 0 1000 64"
        preserveAspectRatio="none"
        :aria-label="`Anteprima densità: ${readings.length} ${readings.length === 1 ? 'lettura' : 'letture'}`"
      >
        <path :d="`${densityPath} L1000,64 L0,64 Z`" class="p-overview-fill" />
        <path :d="densityPath" class="p-overview-line" />
        <rect
          x="0"
          y="0"
          :width="left * 10"
          height="64"
          class="p-overview-shade"
        />
        <rect
          :x="right * 10"
          y="0"
          :width="1000 - right * 10"
          height="64"
          class="p-overview-shade"
        />
        <rect
          :x="left * 10"
          y="1"
          :width="Math.max(1, (right - left) * 10)"
          height="62"
          class="p-overview-selection"
          role="slider"
          tabindex="0"
          aria-label="Periodo selezionato"
          :aria-valuemin="first"
          :aria-valuemax="last"
          :aria-valuenow="from"
          :aria-valuetext="windowLabel"
          @pointerdown="startBrush($event, 'move')"
          @pointermove="moveBrush"
          @pointerup="endBrush"
          @pointercancel="endBrush"
          @keydown="keyBrush($event, 'move')"
        />
      </svg>
      <button
        v-for="kind in ['from', 'to']"
        :key="kind"
        type="button"
        :style="{
          left: `clamp(13px, ${kind === 'from' ? left : right}%, calc(100% - 13px))`,
        }"
        class="p-brush-handle"
        role="slider"
        tabindex="0"
        :aria-label="kind === 'from' ? 'Inizio intervallo' : 'Fine intervallo'"
        :aria-valuemin="first"
        :aria-valuemax="last"
        :aria-valuenow="kind === 'from' ? from : to"
        :aria-valuetext="timestamp(kind === 'from' ? from : to)"
        @pointerdown="startBrush($event, kind)"
        @pointermove="moveBrush"
        @pointerup="endBrush"
        @pointercancel="endBrush"
        @keydown="keyBrush($event, kind)"
      />
    </div>
    <div
      ref="plot"
      class="p-chart-canvas"
      @wheel.prevent="wheel"
      @pointerdown="startPlot"
      @pointermove="movePlot"
      @pointerup="endPlot"
      @pointercancel="cancelPlot"
      @lostpointercapture="endPlot"
    >
      <canvas
        ref="canvas"
        role="img"
        :aria-label="`Grafico a linee: ${visibleCount} ${visibleCount === 1 ? 'lettura' : 'letture'}`"
      />
      <div
        v-if="selection"
        class="p-selection"
        :style="{ left: `${selection.left}px`, width: `${selection.width}px` }"
      />
    </div>
    <div v-if="bounds" class="p-chart-interactions">
      <div class="p-segmented">
        <button
          :class="{ 'p-selected': interaction === 'select' }"
          :aria-pressed="interaction === 'select'"
          @click="interaction = 'select'"
        >
          Seleziona per zoom</button
        ><button
          :class="{ 'p-selected': interaction === 'pan' }"
          :aria-pressed="interaction === 'pan'"
          @click="interaction = 'pan'"
        >
          Sposta
        </button>
      </div>
      <span>Rotella per zoom · su touch, trascina o pizzica</span>
    </div>
    <div class="p-series" role="group" aria-label="Serie del grafico">
      <button
        v-for="metric in allMetrics"
        :key="metric"
        :aria-pressed="metrics.includes(metric)"
        :class="{ 'p-series-on': metrics.includes(metric) }"
        @click="toggle(metric)"
      >
        <span :style="{ background: colors[metric] }" />{{ metricLabels[metric]
        }}<small aria-hidden="true">{{
          metrics.includes(metric) ? '✓' : '+'
        }}</small>
      </button>
    </div>
    <p
      v-if="
        metrics.some(
          (metric) =>
            metric.startsWith('accel') || metric === 'gravity_velocity',
        )
      "
      class="p-help"
    >
      * Unità degli accelerometri non specificata dal gateway. Velocità in punti
      SG/giorno.
    </p>
    <div
      v-if="tooltipReading"
      class="chart-tooltip-text"
      role="status"
      aria-label="Valori nel grafico"
    >
      {{ timestamp(tooltipReading.timestamp) }} · Unix
      {{ tooltipReading.timestamp }}
      <dl>
        <div v-for="metric in activeMeasurements" :key="metric.key">
          <dt>{{ metricLabels[metric.key] }}</dt>
          <dd>{{ tooltipValue(tooltipReading, metric) }}</dd>
        </div>
      </dl>
    </div>
    <div v-if="bounds" class="p-chart-footer">
      <span>Assi adattati alla finestra · linea continua fra le letture</span
      ><button
        class="p-text-button"
        aria-label="Dati grezzi e CSV del grafico"
        @click="emit('raw', $event)"
      >
        Dati grezzi e CSV <NavigationIcon name="arrow" />
      </button>
    </div>
  </section>
</template>
<style scoped>
.chart-tooltip-text {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}

.p-chart-panel {
  --p-panel: #fff;
  --p-bg: #f5f6f8;
  --p-ink: #20313b;
  --p-muted: #74828b;
  --p-line: #e0e6e9;
  --p-accent: #215a61;
  --p-soft: #e9f3f1;
}
.p-chart-panel h2,
.p-chart-panel p {
  margin: 0;
}
.p-chart-panel h2 {
  font-size: 19px;
  font-weight: 650;
  letter-spacing: -0.5px;
}
.p-chart-panel button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 9px 13px;
  color: var(--p-ink);
  border: 1px solid var(--p-line);
  border-radius: 7px;
  background: var(--p-panel);
  cursor: pointer;
  line-height: 1.4;
}
.p-chart-panel button:focus-visible,
.p-overview-selection:focus-visible {
  outline: 3px solid #64b8c9;
  outline-offset: 3px;
}
.p-chart-panel .p-text-button {
  padding: 0;
  color: var(--p-accent);
  border: 0;
  background: transparent;
  font-weight: 600;
}
.p-chart-title .p-overline {
  display: block;
  color: var(--p-muted);
  letter-spacing: 1.8px;
  font-weight: 700;
}
.p-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #36ad8a;
}
.p-help {
  color: var(--p-muted);
  font-size: 12px;
  padding-bottom: 12px;
}
.p-chart-panel {
  min-width: 0;
  border: 1px solid var(--p-line);
  border-radius: 9px;
  padding: 22px;
  background: var(--p-panel);
}
.p-chart-title {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}
.p-chart-title .p-overline {
  font-size: 8px;
  margin-bottom: 4px;
}
.p-live-label {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--p-accent);
  font-size: 10px;
  white-space: nowrap;
}
.p-paused {
  color: var(--p-muted);
}
.p-paused .p-dot {
  background: var(--p-muted);
}
.p-chart-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  margin: 20px 0 22px;
}
.p-segmented {
  display: inline-flex;
  border: 1px solid var(--p-line);
  border-radius: 5px;
  overflow: hidden;
}
.p-segmented button {
  border: 0;
  border-right: 1px solid var(--p-line);
  border-radius: 0;
  font-size: 10px;
  padding: 6px 10px;
  background: transparent;
}
.p-segmented button:last-child {
  border: 0;
}
.p-segmented button:hover,
.p-segmented .p-selected {
  background: var(--p-soft);
  color: var(--p-accent);
}
.p-chart-window {
  margin-left: auto;
  font-size: 10px;
  color: var(--p-muted);
}
.p-chart-panel .p-live-button {
  font-size: 10px;
  padding: 5px 8px;
  color: var(--p-accent);
}
.p-live-button .navigation-icon {
  width: 13px;
  height: 13px;
}
.p-overview-label {
  display: flex;
  justify-content: space-between;
  color: var(--p-muted);
  font-size: 9px;
  margin-bottom: 6px;
}
.p-overview {
  width: 100%;
  height: 50px;
  display: block;
  overflow: visible;
  border-radius: 4px;
  background: var(--p-bg);
  touch-action: none;
  margin-bottom: 24px;
}
.p-overview-fill {
  fill: #4caeaa;
  opacity: 0.12;
}
.p-overview-line {
  fill: none;
  stroke: #48a09b;
  stroke-width: 1.5;
  vector-effect: non-scaling-stroke;
}
.p-overview-shade {
  fill: var(--p-bg);
  opacity: 0.7;
  pointer-events: none;
}
.p-overview-selection {
  fill: #419bd5;
  fill-opacity: 0.08;
  stroke: #69aaca;
  stroke-width: 1;
  cursor: grab;
}
.p-overview-selection:active {
  cursor: grabbing;
}
.p-overview-handle {
  fill: #5999b9;
  stroke: var(--p-panel);
  stroke-width: 1.5;
  cursor: ew-resize;
}
.p-chart-canvas {
  position: relative;
  height: 355px;
  touch-action: none;
  min-width: 0;
}
.p-selection {
  position: absolute;
  top: 0;
  height: 100%;
  background: #418bc729;
  border: 1px solid #69aaca;
  pointer-events: none;
}
.p-chart-interactions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-top: 16px;
}
.p-chart-interactions > span {
  font-size: 9px;
  color: var(--p-muted);
}
.p-series {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 20px 0;
}
.p-series button {
  font-size: 9px;
  color: var(--p-muted);
  padding: 5px 7px;
  gap: 5px;
  border-radius: 4px;
}
.p-series .p-series-on {
  color: var(--p-ink);
  background: var(--p-bg);
  border-color: var(--p-muted);
}
.p-series button > span {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  opacity: 0.4;
}
.p-series .p-series-on > span {
  opacity: 1;
}
.p-series small {
  font-size: 9px;
}
.p-chart-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-top: 1px solid var(--p-line);
  padding-top: 16px;
  gap: 12px;
}
.p-chart-footer > span {
  font-size: 9px;
  color: var(--p-muted);
}
.p-chart-footer button {
  font-size: 10px;
}
.p-chart-footer .navigation-icon {
  width: 14px;
  height: 14px;
}
.p-brush {
  position: relative;
  height: 50px;
  margin-bottom: 24px;
}
.p-brush .p-overview {
  margin: 0;
  height: 100%;
}
.p-chart-panel .p-brush-handle {
  position: absolute;
  top: 50%;
  transform: translate(-50%, -50%);
  width: 26px;
  height: 48px;
  padding: 0;
  border: 0;
  background: transparent;
  cursor: ew-resize;
  touch-action: none;
}
.p-chart-panel .p-brush-overlap .p-brush-handle {
  height: calc(50% - 8px);
}
.p-brush-overlap .p-brush-handle:first-of-type {
  top: 25%;
}
.p-brush-overlap .p-brush-handle:last-of-type {
  top: 75%;
}
.p-brush-handle::before {
  content: '';
  box-sizing: border-box;
  width: 11px;
  height: 36px;
  border: 2px solid var(--p-panel);
  border-radius: 4px;
  background: #5999b9;
  pointer-events: none;
}
.p-brush-overlap .p-brush-handle::before {
  position: absolute;
  left: 50%;
  transform: translate(-50%, -50%);
}
.p-brush-overlap .p-brush-handle:first-of-type::before {
  top: calc(100% + 4px);
}
.p-brush-overlap .p-brush-handle:last-of-type::before {
  top: -4px;
}

@media (max-width: 600px) {
  .p-chart-panel {
    padding: 18px 12px;
    margin: 0 -6px;
  }
  .p-chart-toolbar {
    margin: 18px 0;
  }
  .p-chart-window {
    width: 100%;
    margin-left: 0;
    font-size: 9px;
  }
  .p-overview-label {
    font-size: 8px;
  }
  .p-chart-canvas {
    height: 330px;
  }
  .p-chart-footer,
  .p-chart-interactions {
    flex-wrap: wrap;
  }
  .p-chart-interactions > span {
    font-size: 8px;
  }
  .p-brush {
    height: 46px;
    margin-bottom: 20px;
  }
}
</style>
