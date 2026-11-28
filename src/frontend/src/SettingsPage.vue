<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import NavigationIcon from './NavigationIcon.vue'
import type { GlobalSettings } from './settings'
import { useLatestRequest } from './useLatestRequest'

const settings = ref<GlobalSettings | null>(null)
const draft = ref('')
const unit = ref<'hours' | 'seconds'>('hours')
function setDraft(seconds: number) {
  draft.value = String(unit.value === 'hours' ? seconds / 3600 : seconds)
}
function changeUnit(event: Event) {
  const nextUnit =
    (event.target as HTMLSelectElement).value === 'hours' ? 'hours' : 'seconds'
  if (draft.value !== '') {
    const seconds = Number(draft.value) * (unit.value === 'hours' ? 3600 : 1)
    unit.value = nextUnit
    setDraft(seconds)
  } else {
    unit.value = nextUnit
  }
}

const dirty = ref(false)
const saving = ref(false)
const notice = ref('')
const saveError = ref('')
const { loading, error, run, refresh, invalidate } = useLatestRequest(
  'Non è stato possibile leggere le impostazioni. Riprova.',
)
const numbers = new Intl.NumberFormat('it-IT', { maximumSignificantDigits: 15 })
const dates = new Intl.DateTimeFormat('it-IT', {
  dateStyle: 'medium',
  timeStyle: 'medium',
})
let timer: ReturnType<typeof setInterval> | undefined
let saveController: AbortController | undefined

function accept(payload: GlobalSettings) {
  settings.value = payload
  if (!dirty.value) setDraft(payload.communication_timeout_seconds)
}
async function load(background = false) {
  await run(
    async (signal) => {
      const response = await fetch('/api/settings', {
        signal,
        cache: 'no-store',
      })
      if (!response.ok) throw new Error('Settings unavailable')
      return (await response.json()) as GlobalSettings
    },
    accept,
    background,
  )
}
async function save() {
  if (saving.value) return
  const duration = Number(draft.value) * (unit.value === 'hours' ? 3600 : 1)
  saveError.value = ''
  notice.value = ''
  if (!Number.isFinite(duration) || duration <= 0) {
    saveError.value = 'Inserisci una durata positiva e finita.'
    return
  }
  saving.value = true
  invalidate()
  saveController = new AbortController()
  const signal = saveController.signal
  try {
    const response = await fetch('/api/settings', {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ communication_timeout_seconds: duration }),
      signal: AbortSignal.any([signal, AbortSignal.timeout(10000)]),
    })
    if (!response.ok) throw new Error('Settings not saved')
    const payload = (await response.json()) as GlobalSettings
    if (signal.aborted) return
    dirty.value = false
    accept(payload)
    notice.value =
      'Timeout salvato. Lo stato di applicazione ai dispositivi è indicato sotto.'
  } catch {
    if (signal.aborted) return
    saveError.value =
      'Il salvataggio non è stato confermato. Controlla il collegamento e riprova.'
  } finally {
    if (!signal.aborted) saving.value = false
  }
}
onMounted(() => {
  void load()
  timer = setInterval(() => {
    if (!saving.value && settings.value) refresh(() => load(true))
  }, 1000)
})
onUnmounted(() => {
  clearInterval(timer)
  saveController?.abort()
})
</script>

<template>
  <div class="page-heading">
    <p class="eyebrow">Preferenze generali</p>
    <h1>Impostazioni</h1>
    <p class="description">Le regole comuni al tuo birrificio.</p>
  </div>
  <section class="settings-card settings-timeout" aria-label="Timeout globale">
    <p class="eyebrow">Comunicazione e sicurezza</p>
    <h2>Timeout di comunicazione</h2>
    <p>Una sola durata, in entrambe le direzioni.</p>
    <p v-if="loading" role="status">Caricamento impostazioni…</p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <button
      v-if="error"
      class="text-button"
      :disabled="loading || saving"
      @click="load()"
    >
      Riprova impostazioni
    </button>
    <form v-if="settings" @submit.prevent="save">
      <label for="communication-timeout">{{
        unit === 'hours'
          ? 'Dopo quante ore senza comunicazione?'
          : 'Timeout di comunicazione (secondi)'
      }}</label>
      <div class="timeout-unit">
        <input
          id="communication-timeout"
          v-model="draft"
          type="number"
          step="any"
          required
          :disabled="saving"
          @input="dirty = true"
        />
        <select
          :value="unit"
          aria-label="Unità del timeout"
          :disabled="saving"
          @change="changeUnit"
        >
          <option value="hours">ore</option>
          <option value="seconds">secondi</option>
        </select>
      </div>
      <div class="settings-rules" aria-label="Regole di sicurezza">
        <div>
          <NavigationIcon name="devices" />
          <p>
            <strong>Il server non riceve letture</strong
            ><span
              >Alla scadenza sospende la regolazione e richiede lo
              spegnimento.</span
            >
          </p>
        </div>
        <div>
          <NavigationIcon name="clock" />
          <p>
            <strong>Il dispositivo non riceve comandi</strong
            ><span>Si spegne autonomamente dopo lo stesso intervallo.</span>
          </p>
        </div>
      </div>
      <p class="timeout-help">
        La fermentazione continua. Modificare il timeout non riaccende un
        dispositivo. Leggere lo stato o sincronizzare la configurazione non
        rinnova questi contatti.
      </p>
      <button class="refresh" type="submit" :disabled="saving || loading">
        {{ saving ? 'Salvataggio…' : 'Salva impostazioni' }}
      </button>
    </form>
    <p v-if="settings" aria-label="Timeout desiderato" class="timeout-current">
      Timeout desiderato:
      <strong
        ><template v-if="settings.communication_timeout_seconds % 3600 === 0"
          >{{ numbers.format(settings.communication_timeout_seconds / 3600) }}
          {{ settings.communication_timeout_seconds === 3600 ? 'ora' : 'ore' }}
          · </template
        >{{ numbers.format(settings.communication_timeout_seconds) }} s</strong
      >
      · Revisione {{ settings.revision }}
    </p>
    <p v-if="saveError" class="error" role="alert">{{ saveError }}</p>
    <p
      v-if="notice"
      class="operation-notice"
      role="status"
      aria-label="Esito salvataggio"
    >
      {{ notice }}
    </p>
  </section>
  <section
    v-if="settings"
    class="settings-sync"
    aria-label="Sincronizzazione dei dispositivi"
  >
    <h2>Applicazione ai dispositivi</h2>
    <p class="description">
      Il salvataggio conferma il valore richiesto. Solo la risposta del
      dispositivo conferma la configurazione applicata.
    </p>
    <p v-if="settings.devices.length === 0">
      Nessun dispositivo termico registrato.
    </p>
    <section
      v-for="device in settings.devices"
      :key="device.id"
      class="settings-card settings-device"
      :aria-label="`Sincronizzazione ${device.name}`"
    >
      <h3>{{ device.name }}</h3>
      <p role="status" :data-status="device.status">
        {{
          device.status === 'confirmed'
            ? 'Sincronizzato'
            : device.status === 'error'
              ? 'Errore di sincronizzazione'
              : 'Sincronizzazione in attesa'
        }}
      </p>
      <p class="fermentation-period">
        Richiesto: {{ numbers.format(device.desired_timeout_seconds) }} s ·
        Revisione {{ device.desired_revision }}
      </p>
      <template
        v-if="
          device.applied_revision !== null &&
          device.applied_timeout_seconds !== null
        "
      >
        <p class="fermentation-period">
          Revisione confermata: {{ device.applied_revision }}
        </p>
        <p class="fermentation-period">
          Ultimo timeout confermato:
          {{ numbers.format(device.applied_timeout_seconds) }} s
        </p>
        <p v-if="device.confirmed_at" class="fermentation-period">
          Ultima conferma:
          <time :datetime="device.confirmed_at">{{
            dates.format(new Date(device.confirmed_at))
          }}</time>
        </p>
      </template>
      <p v-else class="fermentation-period">
        Applicazione non ancora confermata.
      </p>
      <p v-if="device.error" class="error">{{ device.error }}</p>
    </section>
  </section>
</template>
