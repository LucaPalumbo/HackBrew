<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import MeasurementChart from './MeasurementChart.vue'
import RawReadings from './RawReadings.vue'
import ReadingSummary from './ReadingSummary.vue'
import type { PillSnapshot, Reading } from './readings'
import type { MeasurementKey } from './measurements'
import { useLatestRequest } from './useLatestRequest'

const props = defineProps<{ pill: PillSnapshot; revision: number }>()
const metrics: { key: MeasurementKey; label: string; unit: string }[] = [
  {
    key: 'gravity_velocity',
    label: 'Velocità densità',
    unit: 'punti SG/giorno',
  },
  { key: 'accel_x', label: 'Accelerazione X', unit: 'unità non specificata' },
  { key: 'accel_y', label: 'Accelerazione Y', unit: 'unità non specificata' },
  { key: 'accel_z', label: 'Accelerazione Z', unit: 'unità non specificata' },
]
const numbers = new Intl.NumberFormat('it-IT', { maximumFractionDigits: 6 })
const dates = new Intl.DateTimeFormat('it-IT', {
  dateStyle: 'medium',
  timeStyle: 'medium',
})

const history = ref<Reading[]>([])
const { error, run, refresh } = useLatestRequest(
  'Non è stato possibile recuperare le letture della pillola.',
)
async function load(background = false) {
  await run(
    async (signal) => {
      const response = await fetch(
        `/api/pills/${encodeURIComponent(props.pill.id)}/readings`,
        { signal, cache: 'no-store' },
      )
      if (!response.ok) throw new Error('Diagnostic readings unavailable')
      return (await response.json()) as { readings: Reading[] }
    },
    (payload) => {
      history.value = payload.readings
    },
    background,
  )
}
watch(
  () => props.revision,
  () => refresh(() => load(history.value.length > 0)),
  { immediate: true },
)

const readings = computed(() =>
  history.value.length
    ? history.value
    : props.pill.reading
      ? [props.pill.reading]
      : [],
)
const bounds = computed<[number, number]>(() => {
  const first = readings.value[0]?.timestamp ?? 0
  return [
    first,
    Math.max(first + 0.001, readings.value.at(-1)?.timestamp ?? first),
  ]
})
const inspection = ref<[number, number] | null>(null)
const liveSpan = ref<number | null>(24 * 3600)
const range = computed<[number, number]>(() => {
  const [first, last] = bounds.value
  if (inspection.value) {
    const [start, end] = inspection.value
    const span = Math.min(end - start, last - first)
    const left = Math.max(first, Math.min(start, last - span))
    return [left, left + span]
  }
  return [
    liveSpan.value === null ? first : Math.max(first, last - liveSpan.value),
    last,
  ]
})
function preset(hours: number | null) {
  liveSpan.value = hours === null ? null : hours * 3600
  inspection.value = null
}
function returnLive() {
  liveSpan.value = range.value[1] - range.value[0]
  inspection.value = null
}
const raw = ref<{ range: [number, number]; readings: Reading[] } | null>(null)
let rawOpener: HTMLButtonElement | null = null
function openRaw(event: MouseEvent) {
  rawOpener = event.currentTarget as HTMLButtonElement
  raw.value = { range: [...range.value], readings: readings.value }
}
function closeRaw() {
  raw.value = null
  void nextTick(() => rawOpener?.focus())
}
</script>

<template>
  <template v-if="pill.reading">
    <div class="detail-trend">
      <MeasurementChart
        :readings="readings"
        :bounds="bounds"
        :range="range"
        :following="!inspection"
        overview-label="Densità · letture della pillola"
        @range="(start, end) => (inspection = [start, end])"
        @preset="preset"
        @live="returnLive"
        @raw="openRaw"
      />
      <aside
        class="detail-last-reading"
        aria-label="Ultima lettura diagnostica"
      >
        <ReadingSummary :reading="pill.reading" show-battery precise />
        <div class="detail-cycle-summary">
          <p>{{ pill.name }}</p>
          <p>{{ pill.mac }}</p>
        </div>
      </aside>
    </div>
    <p v-if="error" class="error" role="alert">
      {{ error }}
      <button type="button" class="text-button" @click="load()">
        Riprova letture
      </button>
    </p>
    <section class="diagnostic-details" aria-label="Dettagli della lettura">
      <h2>Dettagli della lettura</h2>
      <div class="diagnostic-metrics">
        <section
          v-for="metric in metrics"
          :key="metric.key"
          :aria-label="metric.label"
        >
          <h3>{{ metric.label }}</h3>
          <p
            v-if="
              metric.key === 'gravity_velocity' && pill.reading.valid === false
            "
          >
            Non disponibile (misura non valida)<br />
            Valore ricevuto:
            {{
              pill.reading.gravity_velocity === null
                ? 'Non disponibile'
                : numbers.format(pill.reading.gravity_velocity)
            }}
          </p>
          <p v-else>
            {{
              pill.reading[metric.key] === null
                ? 'Non disponibile'
                : numbers.format(pill.reading[metric.key]!)
            }}
          </p>
          <small>{{ metric.unit }}</small>
        </section>
      </div>
      <dl class="diagnostic-times">
        <div>
          <dt>Prima ricezione della lettura</dt>
          <dd>
            <time :datetime="pill.reading.received_at">{{
              dates.format(new Date(pill.reading.received_at))
            }}</time>
          </dd>
        </div>
        <div v-if="pill.last_received_at">
          <dt>Ultima comunicazione</dt>
          <dd>
            <time :datetime="pill.last_received_at">{{
              dates.format(new Date(pill.last_received_at))
            }}</time>
          </dd>
        </div>
      </dl>
    </section>
    <RawReadings
      v-if="raw"
      :identifier="pill.id"
      :fermentation-name="pill.name"
      pill
      :range="raw.range"
      :readings="raw.readings"
      @close="closeRaw"
    />
  </template>
</template>
