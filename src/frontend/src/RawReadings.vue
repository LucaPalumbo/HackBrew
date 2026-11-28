<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, useId } from 'vue'
import {
  measurements,
  formatMeasurement,
  type MeasurementKey,
} from './measurements'
import NavigationIcon from './NavigationIcon.vue'
import type { Reading } from './readings'
import { useLatestRequest } from './useLatestRequest'

const props = defineProps<{
  identifier: string
  fermentationName: string
  range: [number, number]
  bounds: [number, number]
}>()
const emit = defineEmits<{ close: [] }>()
const dialog = ref<HTMLDialogElement>()
const heading = ref<HTMLHeadingElement>()
const closeButton = ref<HTMLButtonElement>()
const retryButton = ref<HTMLButtonElement>()
const tableRegion = ref<HTMLDivElement>()
const titleId = useId()
const readings = ref<Reading[]>([])
const latest = computed(() => readings.value.at(-1))
function rawValue(reading: Reading, key: MeasurementKey) {
  const value = reading[key]
  return value == null ? 'Non disponibile' : formatMeasurement(value, key)
}
const scope = ref<'period' | 'all'>('period')
const selected = computed(() =>
  scope.value === 'period' ? props.range : props.bounds,
)
const cursors = ref<Array<string | null>>([null])
const nextBefore = ref<string | null>(null)
let requestedBefore: string | null = null
let requestedDirection: 'refresh' | 'older' | 'newer' = 'refresh'
function changeScope() {
  cursors.value = [null]
  nextBefore.value = null
  void load(null, 'refresh')
}
function older() {
  if (nextBefore.value) void load(nextBefore.value, 'older')
}
function newer() {
  if (cursors.value.length > 1)
    void load(cursors.value[cursors.value.length - 2], 'newer')
}
const { loading, error, run } = useLatestRequest(
  'Non è stato possibile recuperare i dati grezzi. Riprova.',
)
const previousOverflow = document.body.style.overflow
function trapFocus(event: KeyboardEvent) {
  if (event.key !== 'Tab') return
  const controls = dialog.value?.querySelectorAll<HTMLElement>(
    'button:not([disabled]), select, [tabindex="0"]',
  )
  const first = controls?.[0],
    last = controls?.[controls.length - 1]
  if (
    event.shiftKey &&
    (document.activeElement === first ||
      document.activeElement === heading.value)
  ) {
    event.preventDefault()
    last?.focus()
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault()
    first?.focus()
  }
}
async function fetchPage(
  [from, to]: [number, number],
  before: string | null,
  signal: AbortSignal,
) {
  const query = new URLSearchParams({
    limit: '200',
    from_timestamp: String(from),
    to_timestamp: String(to),
  })
  if (before) query.set('before', before)
  const response = await fetch(
    `/api/fermentations/${encodeURIComponent(props.identifier)}/readings?${query}`,
    { signal, cache: 'no-store' },
  )
  if (!response.ok) throw new Error('Raw readings unavailable')
  return (await response.json()) as {
    readings: Reading[]
    next_before: string | null
  }
}

const {
  loading: exporting,
  error: exportError,
  run: runExport,
} = useLatestRequest('Non è stato possibile scaricare il CSV. Riprova.')

function csvRow(values: (string | number | boolean | null)[]) {
  return (
    values
      .map((value) => `"${String(value ?? '').replaceAll('"', '""')}"`)
      .join(',') + '\r\n'
  )
}

function downloadCsv() {
  if (exporting.value) return
  const range = selected.value
  void runExport(
    async (signal) => {
      const header = csvRow([
        'timestamp',
        ...measurements.map((metric) => metric.key),
        'valid',
        'received_at',
        'pill_id',
        'pill_mac',
      ])
      const pages: string[] = []
      let before: string | null = null
      do {
        const page = await fetchPage(range, before, signal)
        pages.unshift(
          page.readings
            .map((reading) =>
              csvRow([
                reading.timestamp,
                ...measurements.map((metric) => reading[metric.key]),
                reading.valid,
                reading.received_at,
                reading.pill_id,
                reading.pill_mac,
              ]),
            )
            .join(''),
        )
        before = page.next_before
      } while (before)
      return new Blob([header, ...pages], { type: 'text/csv;charset=utf-8' })
    },
    (csv) => {
      const url = URL.createObjectURL(csv)
      const link = document.createElement('a')
      link.href = url
      link.download = `letture-${props.identifier}.csv`
      link.click()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    },
  )
}

async function load(
  before: string | null = requestedBefore,
  direction: 'refresh' | 'older' | 'newer' = requestedDirection,
) {
  const focusOrigin = document.activeElement
  const keepFocus =
    focusOrigin instanceof HTMLButtonElement &&
    focusOrigin !== closeButton.value &&
    dialog.value?.contains(focusOrigin)
  let pendingFocus: HTMLHeadingElement | undefined
  const canRestoreFocus = () => {
    const current = document.activeElement
    return (
      dialog.value?.open &&
      (current === document.body ||
        current === dialog.value ||
        current === focusOrigin ||
        current === pendingFocus)
    )
  }
  requestedBefore = before
  requestedDirection = direction
  readings.value = []
  const request = run(
    (signal) => fetchPage(selected.value, before, signal),
    (result) => {
      readings.value = result.readings
      nextBefore.value = result.next_before
      if (direction === 'older') cursors.value.push(before)
      if (direction === 'newer') cursors.value.pop()
      requestedDirection = 'refresh'
    },
  )
  if (keepFocus) {
    await nextTick()
    if (canRestoreFocus()) {
      pendingFocus = heading.value
      pendingFocus?.focus({ preventScroll: true })
    }
  }
  const accepted = await request
  if (keepFocus && (accepted || error.value)) {
    await nextTick()
    if (canRestoreFocus()) {
      const target =
        (error.value ? retryButton.value : tableRegion.value) ??
        closeButton.value
      target?.focus({ preventScroll: true })
    }
  }
  return accepted
}
onMounted(() => {
  dialog.value?.showModal()
  document.body.style.overflow = 'hidden'
  void load()
})
onUnmounted(() => {
  document.body.style.overflow = previousOverflow
})
</script>

<template>
  <dialog
    ref="dialog"
    class="raw-dialog"
    :aria-labelledby="titleId"
    @close="emit('close')"
    @keydown="trapFocus"
  >
    <header>
      <div>
        <p class="eyebrow">{{ fermentationName }}</p>
        <h2 :id="titleId" ref="heading" tabindex="-1">Dati grezzi</h2>
      </div>
      <button
        ref="closeButton"
        type="button"
        class="text-button"
        autofocus
        aria-label="Chiudi dati grezzi"
        @click="dialog?.close()"
      >
        <NavigationIcon name="close" />
      </button>
    </header>
    <div class="raw-toolbar">
      <label
        >Ambito dei dati
        <select
          v-model="scope"
          aria-label="Ambito dei dati"
          @change="changeScope"
        >
          <option value="period">Periodo del grafico</option>
          <option value="all">Intera fermentazione</option>
        </select>
      </label>
      <button
        type="button"
        class="refresh"
        :aria-disabled="exporting"
        @click="downloadCsv"
      >
        <NavigationIcon name="download" />Scarica CSV
      </button>
    </div>
    <p v-if="exporting" role="status">Preparazione CSV…</p>
    <p v-if="exportError" role="alert">{{ exportError }}</p>
    <p class="raw-period">
      Dal {{ new Date(selected[0] * 1000).toLocaleString('it-IT') }} al
      {{ new Date(selected[1] * 1000).toLocaleString('it-IT') }}. Il periodo è
      fissato all’apertura.
    </p>
    <p>
      Le velocità non valide restano consultabili qui e sono escluse dal
      grafico. Scorri la tabella in orizzontale per vedere tutte le misure.
    </p>
    <p v-if="latest && !loading && !error" aria-label="Riepilogo storico">
      Ultima lettura mostrata:
      {{ formatMeasurement(latest.specific_gravity, 'specific_gravity') }} SG ·
      {{ formatMeasurement(latest.temperature, 'temperature') }} °C ·
      {{ formatMeasurement(latest.battery, 'battery') }}% batteria
    </p>
    <p v-if="loading" role="status">Caricamento dati grezzi…</p>
    <p v-else-if="error" role="alert">
      {{ error }}
      <button
        ref="retryButton"
        type="button"
        class="text-button"
        @click="load()"
      >
        Riprova dati grezzi
      </button>
    </p>
    <p v-else-if="!readings.length" role="status">
      Nessuna lettura nell’ambito selezionato.
    </p>
    <div
      v-if="!loading && !error && readings.length"
      ref="tableRegion"
      class="readings-table"
      tabindex="0"
      aria-label="Scorri le letture storiche"
    >
      <table aria-label="Letture della fermentazione">
        <thead>
          <tr>
            <th scope="col">Acquisizione</th>
            <th v-for="metric in measurements" :key="metric.key" scope="col">
              {{ metric.label }}
            </th>
            <th scope="col">Validità</th>
            <th scope="col">Ricezione</th>
            <th scope="col">Pillola</th>
            <th scope="col">MAC Bluetooth</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(reading, index) in readings" :key="index">
            <td>
              <time
                :datetime="new Date(reading.timestamp * 1000).toISOString()"
                >{{
                  new Date(reading.timestamp * 1000).toLocaleString('it-IT')
                }}</time
              ><span class="exact-timestamp"
                >Unix: {{ reading.timestamp }}</span
              >
            </td>
            <td v-for="metric in measurements" :key="metric.key">
              {{ rawValue(reading, metric.key) }}
            </td>
            <td>
              {{
                reading.valid === true
                  ? 'Valida'
                  : reading.valid === false
                    ? 'Non valida'
                    : 'Non dichiarata'
              }}
            </td>
            <td>{{ reading.received_at }}</td>
            <td>{{ reading.pill_id }}</td>
            <td>{{ reading.pill_mac }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <nav
      v-if="!loading && !error && readings.length"
      aria-label="Pagine dei dati grezzi"
      class="history-navigation"
    >
      <button
        type="button"
        class="text-button"
        :disabled="cursors.length === 1"
        @click="newer"
      >
        Letture più recenti
      </button>
      <span>{{ readings.length }} letture mostrate</span>
      <button
        type="button"
        class="text-button"
        :disabled="!nextBefore"
        @click="older"
      >
        Letture precedenti
      </button>
    </nav>
  </dialog>
</template>

<style scoped>
.raw-dialog {
  width: min(1140px, 92vw);
  max-width: none;
  max-height: 92dvh;
  border: 1px solid #dce3e7;
  border-radius: 12px;
  padding: 28px;
  color: inherit;
  background: white;
  box-shadow: 0 20px 80px #071c3c40;
}
.raw-dialog[open] {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.raw-dialog::backdrop {
  background: #0a192c80;
}
header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 12px;
}
header .text-button {
  border: 0;
  background: transparent;
}
h2,
p {
  margin: 0;
}
.raw-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
}
.raw-toolbar .refresh {
  margin: 0;
  width: auto;
}
header h2 {
  font-size: 25px;
  margin: 5px 0 0;
}
label {
  display: grid;
  min-width: min(100%, 240px);
  gap: 8px;
  font-size: 13px;
  font-weight: 600;
}
select {
  font: inherit;
  padding: 10px;
  border: 1px solid #e0e6e9;
  border-radius: 6px;
  background: white;
}
.readings-table {
  overflow: auto;
  min-height: 0;
  border: 0;
  border-radius: 0;
}
nav.history-navigation {
  margin: 0;
}
table {
  font-size: 11px;
}
th,
td {
  white-space: nowrap;
  padding: 12px 14px;
}
@media (max-width: 640px) {
  .raw-toolbar {
    align-items: stretch;
    flex-direction: column;
  }
  .raw-toolbar .refresh {
    align-self: flex-start;
  }
  .raw-dialog {
    margin: 0;
    width: 100vw;
    height: 100dvh;
    max-height: none;
    padding: 16px;
    border: 0;
    border-radius: 0;
  }
}
</style>
