<script setup lang="ts">
import NavigationIcon from './NavigationIcon.vue'
import {
  controlModeNames,
  regulationNames,
  type FermentationSummary,
} from './fermentations'
import type { CommunicationStatus } from './communication'
defineProps<{
  fermentation: FermentationSummary
  communication?: CommunicationStatus
}>()
defineEmits<{ select: [id: string] }>()
const dates = new Intl.DateTimeFormat('it-IT', {
  dateStyle: 'medium',
  timeStyle: 'short',
})
const periods = new Intl.DateTimeFormat('it-IT', {
  day: 'numeric',
  month: 'short',
})
const temperatures = new Intl.NumberFormat('it-IT', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
})
</script>
<template>
  <button
    class="home-card"
    :class="{
      'home-card-active': fermentation.status === 'active',
      'home-card-warning':
        fermentation.status === 'active' &&
        (fermentation.regulation?.status === 'suspended' ||
          ['timed_out', 'unconfirmed_timeout'].includes(communication ?? '')),
    }"
    :aria-label="`Apri ${fermentation.name}, ${dates.format(new Date(fermentation.started_at))}`"
    @click="$emit('select', fermentation.id)"
  >
    <div class="home-card-top">
      <span class="card-beer-symbol" aria-hidden="true"
        ><NavigationIcon name="beer" /></span
      ><span
        class="home-card-status"
        :class="{
          'status-warning': fermentation.regulation?.status === 'suspended',
        }"
        >{{
          fermentation.status === 'concluded'
            ? 'Conclusa'
            : fermentation.regulation?.status === 'suspended'
              ? regulationNames.suspended
              : 'In fermentazione'
        }}</span
      ><span class="card-open-arrow"><NavigationIcon name="arrow" /></span>
    </div>
    <span class="eyebrow">{{
      fermentation.status === 'active'
        ? 'Fermentazione attiva'
        : 'Dal tuo archivio'
    }}</span>
    <h2>{{ fermentation.name }}</h2>
    <div class="home-card-period">
      <time
        :datetime="fermentation.started_at"
        :title="dates.format(new Date(fermentation.started_at))"
        >{{ periods.format(new Date(fermentation.started_at)) }}</time
      >
      <template v-if="fermentation.ended_at">
        —
        <time
          :datetime="fermentation.ended_at"
          :title="dates.format(new Date(fermentation.ended_at))"
          >{{ periods.format(new Date(fermentation.ended_at)) }}</time
        >
      </template>
      <template v-else> → in corso</template>
    </div>
    <div v-if="fermentation.latest_reading" class="home-card-values">
      <div>
        <span>Temperatura</span
        ><strong
          >{{ temperatures.format(fermentation.latest_reading.temperature)
          }}<small> °C</small></strong
        >
      </div>
      <div>
        <span>Densità</span
        ><strong
          >{{ fermentation.latest_reading.specific_gravity.toFixed(3)
          }}<small> SG</small></strong
        >
      </div>
      <div v-if="fermentation.status === 'active'" class="home-card-battery">
        <span>Batteria pillola</span
        ><strong
          >{{ fermentation.latest_reading.battery.toFixed(0)
          }}<small> %</small></strong
        >
      </div>
    </div>
    <p v-else class="home-card-empty">Nessuna lettura registrata</p>
    <p
      v-if="fermentation.status === 'active'"
      class="card-communication"
      :class="{
        'card-communication-warning': [
          'timed_out',
          'unconfirmed_timeout',
        ].includes(communication ?? ''),
      }"
    >
      {{
        communication === 'unconfirmed_timeout'
          ? 'Ultima comunicazione confermata oltre il timeout'
          : communication === 'unknown'
            ? 'Comunicazione non disponibile'
            : communication === 'timed_out'
              ? 'Timeout di comunicazione superato'
              : fermentation.latest_reading
                ? 'Ultima lettura disponibile'
                : 'In attesa della prima lettura'
      }}
    </p>
    <div class="home-card-footer">
      <span>{{
        fermentation.regulation
          ? regulationNames[fermentation.regulation.status]
          : fermentation.status === 'concluded'
            ? 'Visualizza il riepilogo'
            : fermentation.control_mode === 'monitor_only'
              ? 'Solo monitoraggio · nessuna regolazione'
              : controlModeNames[fermentation.control_mode]
      }}</span
      ><span v-if="fermentation.control_mode !== 'monitor_only'"
        >Fascia {{ fermentation.temperature_min }}–{{
          fermentation.temperature_max
        }}
        °C<template v-if="fermentation.regulation?.actual_mode === null">
          · Effettivo: sconosciuto</template
        ></span
      ><span class="home-card-open">Apri <NavigationIcon name="arrow" /></span>
    </div>
  </button>
</template>
