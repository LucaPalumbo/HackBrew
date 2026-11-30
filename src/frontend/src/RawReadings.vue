<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, useId, watch } from 'vue'
import { formatMeasurement, measurements } from './measurements'
import NavigationIcon from './NavigationIcon.vue'
import {
  loadFermentationExportCutoff,
  loadFermentationReadings,
} from './fermentationReadings'
import type { Reading } from './readings'
import { useLatestRequest } from './useLatestRequest'

const props = defineProps<{
  identifier: string
  fermentationName: string
  pill?: boolean
  range: [number, number]
  readings: Reading[]
}>()
const emit = defineEmits<{ close: [] }>()
const dialog = ref<HTMLDialogElement>()
const titleId = useId()
const scope = ref<'window' | 'all'>('window')
const page = ref(0)
const pageSize = 10
const {
  loading: exporting,
  error: exportError,
  run: exportReadings,
  invalidate: clearExport,
} = useLatestRequest('Impossibile scaricare il CSV. Riprova.')
const labels = [
  'Temperatura',
  'Densità',
  'Batteria',
  'Velocità',
  'Accelerometro X',
  'Accelerometro Y',
  'Accelerometro Z',
]
const dates = new Intl.DateTimeFormat('it-IT', {
  day: 'numeric',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
})
const rows = computed(() =>
  scope.value === 'all'
    ? props.readings
    : props.readings.filter(
        (reading) =>
          reading.timestamp >= props.range[0] &&
          reading.timestamp <= props.range[1],
      ),
)
const pages = computed(() =>
  Math.max(1, Math.ceil(rows.value.length / pageSize)),
)
const visible = computed(() =>
  rows.value.slice(page.value * pageSize, (page.value + 1) * pageSize),
)
watch(scope, () => {
  page.value = 0
  clearExport()
})

function csvRow(values: (string | number | boolean | null)[]) {
  return (
    values
      .map((value) => `"${String(value ?? '').replaceAll('"', '""')}"`)
      .join(',') + '\r\n'
  )
}
function downloadCsv() {
  if (props.pill) {
    saveCsv(rows.value)
    return
  }
  const capturedWindow =
    scope.value === 'window'
      ? { from: props.range[0], to: props.range[1] }
      : null
  void exportReadings(async (signal) => {
    if (capturedWindow)
      return loadFermentationReadings(props.identifier, capturedWindow, signal)
    // Fix the full-cycle upper bound once at export initiation.
    const cutoff = await loadFermentationExportCutoff(props.identifier, signal)
    return cutoff === null
      ? []
      : loadFermentationReadings(props.identifier, { to: cutoff }, signal)
  }, saveCsv)
}
function saveCsv(readings: Reading[]) {
  const contents = [
    csvRow([
      'timestamp',
      ...measurements.map((metric) => metric.key),
      'valid',
      'received_at',
      'pill_id',
      'pill_mac',
    ]),
  ]
  for (const reading of readings) {
    contents.push(
      csvRow([
        reading.timestamp,
        ...measurements.map((metric) => reading[metric.key]),
        reading.valid,
        reading.received_at,
        reading.pill_id,
        reading.pill_mac,
      ]),
    )
  }
  const url = URL.createObjectURL(
    new Blob(contents, { type: 'text/csv;charset=utf-8' }),
  )
  const link = document.createElement('a')
  link.href = url
  link.download = `letture-${props.identifier}.csv`
  link.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
function readingDetails(reading: Reading) {
  return `${new Date(reading.timestamp * 1000).toISOString()} · Unix: ${reading.timestamp}\nRicezione: ${reading.received_at}\nPillola: ${reading.pill_id} · ${reading.pill_mac}`
}
function closeOnBackdrop(event: MouseEvent) {
  const box = dialog.value?.getBoundingClientRect()
  if (
    box &&
    (event.clientX < box.left ||
      event.clientX > box.right ||
      event.clientY < box.top ||
      event.clientY > box.bottom)
  )
    dialog.value?.close()
}
function trapFocus(event: KeyboardEvent) {
  if (event.key !== 'Tab') return
  const controls = dialog.value?.querySelectorAll<HTMLElement>(
    'button:not([disabled]), select, [tabindex="0"]',
  )
  const first = controls?.[0]
  const last = controls?.[controls.length - 1]
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault()
    last?.focus()
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault()
    first?.focus()
  }
}
const previousOverflow = document.body.style.overflow
onMounted(() => {
  dialog.value?.showModal()
  document.body.style.overflow = 'hidden'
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
    @click.self="closeOnBackdrop"
    @keydown="trapFocus"
  >
    <header>
      <div>
        <span class="eyebrow">{{ fermentationName }}</span>
        <h2 :id="titleId">Dati grezzi</h2>
      </div>
      <button
        type="button"
        class="raw-close"
        autofocus
        aria-label="Chiudi dati grezzi"
        @click="dialog?.close()"
      >
        <NavigationIcon name="close" />
      </button>
    </header>
    <div class="raw-toolbar">
      <label>
        Periodo
        <select v-model="scope">
          <option value="window">Intervallo del grafico</option>
          <option value="all">
            {{ pill ? 'Tutte le letture disponibili' : 'Intera fermentazione' }}
          </option>
        </select>
      </label>
      <button
        type="button"
        class="raw-export"
        aria-label="Scarica CSV"
        :disabled="exporting"
        @click="downloadCsv"
      >
        <NavigationIcon name="download" />{{
          exporting ? 'Preparazione CSV…' : `Scarica CSV (${rows.length})`
        }}
      </button>
    </div>
    <p v-if="exportError" class="error" role="alert">{{ exportError }}</p>
    <p class="raw-help">
      Tutte le metriche ricevute. Il CSV contiene ogni lettura del periodo,
      anche quelle nelle altre pagine.
    </p>
    <div class="raw-table" tabindex="0" aria-label="Scorri le letture storiche">
      <table
        :aria-label="
          pill ? 'Letture della pillola' : 'Letture della fermentazione'
        "
      >
        <thead>
          <tr>
            <th scope="col">Data e ora</th>
            <th
              v-for="(metric, index) in measurements"
              :key="metric.key"
              scope="col"
            >
              {{ labels[index] }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(reading, index) in visible" :key="index">
            <td>
              <time
                :datetime="new Date(reading.timestamp * 1000).toISOString()"
                :title="readingDetails(reading)"
              >
                {{ dates.format(new Date(reading.timestamp * 1000)) }}
              </time>
            </td>
            <td
              v-for="metric in measurements"
              :key="metric.key"
              :title="
                metric.key === 'gravity_velocity' && reading.valid === false
                  ? 'Non valida'
                  : undefined
              "
            >
              {{
                reading[metric.key] === null
                  ? '—'
                  : formatMeasurement(reading[metric.key]!, metric.key)
              }}
            </td>
          </tr>
          <tr v-if="!visible.length">
            <td colspan="8">Nessuna lettura in questo intervallo.</td>
          </tr>
        </tbody>
      </table>
    </div>
    <footer>
      <span
        >{{ rows.length }} letture · pagina {{ page + 1 }} di {{ pages }}</span
      >
      <nav aria-label="Pagine dei dati grezzi">
        <button type="button" :disabled="page === 0" @click="page--">
          Precedente
        </button>
        <button type="button" :disabled="page + 1 >= pages" @click="page++">
          Successiva
        </button>
      </nav>
    </footer>
  </dialog>
</template>

<style scoped>
.raw-dialog {
  width: min(1140px, 92vw);
  max-width: none;
  max-height: 92dvh;
  overflow: auto;
  padding: 28px;
  border: 1px solid #e0e6e9;
  border-radius: 12px;
  background: white;
  color: inherit;
  box-shadow: 0 20px 80px #071c3c40;
}
.raw-dialog::backdrop {
  background: #0a192c80;
}
header,
.raw-toolbar,
footer {
  display: flex;
  justify-content: space-between;
  gap: 16px;
}
header {
  align-items: center;
  gap: 20px;
  margin-bottom: 26px;
}
header h2 {
  margin: 5px 0 0;
  font-size: 25px;
  font-weight: 650;
}
.raw-dialog button {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 9px 13px;
  border: 1px solid #e0e6e9;
  border-radius: 7px;
  background: white;
  color: inherit;
  cursor: pointer;
  font: inherit;
  line-height: 1.4;
}
.raw-dialog button:disabled {
  opacity: 0.42;
  cursor: default;
}
.raw-dialog .raw-close {
  border: 0;
  padding: 6px;
}
.raw-dialog .raw-export {
  background: #215a61;
  color: white;
  border-color: #215a61;
  font-weight: 600;
}
.raw-toolbar {
  align-items: flex-end;
  margin-bottom: 16px;
}
label {
  display: grid;
  min-width: min(100%, 240px);
  gap: 8px;
  font-size: 13px;
  font-weight: 600;
}
select {
  padding: 9px 11px;
  min-height: 42px;
  border: 1px solid #e0e6e9;
  border-radius: 6px;
  background: white;
  color: inherit;
  font: inherit;
}
.raw-help {
  margin: 0;
  color: #74828b;
  font-size: 12px;
  line-height: 1.65;
}
.raw-table {
  overflow-x: auto;
  margin: 22px 0;
}
.raw-table table {
  width: 100%;
  border-collapse: collapse;
  font-size: 11px;
  white-space: nowrap;
}
.raw-table th,
.raw-table td {
  padding: 12px 14px;
  border-bottom: 1px solid #e0e6e9;
  background: white;
}
.raw-table th {
  color: #74828b;
  font-size: 10px;
  font-weight: 500;
}
.raw-table td {
  font-variant-numeric: tabular-nums;
}
footer {
  align-items: center;
  color: #627580;
  font-size: 11px;
}
footer nav {
  display: flex;
  gap: 10px;
}
@media (max-width: 640px) {
  .raw-dialog {
    margin: 0;
    width: 100vw;
    height: 100dvh;
    max-height: none;
    padding: 24px 18px;
    border: 0;
    border-radius: 0;
  }
  .raw-toolbar,
  footer {
    flex-wrap: wrap;
  }
  .raw-toolbar label {
    width: 100%;
  }
  .raw-toolbar .raw-export {
    font-size: 12px;
  }
}
</style>
