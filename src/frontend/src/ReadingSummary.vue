<script setup lang="ts">
import type { Reading } from './readings'
defineProps<{ reading: Reading; showBattery: boolean; precise?: boolean }>()
const dates = new Intl.DateTimeFormat('it-IT', {
  dateStyle: 'medium',
  timeStyle: 'medium',
})
const numbers = new Intl.NumberFormat('it-IT', { maximumFractionDigits: 6 })
const temperatures = new Intl.NumberFormat('it-IT', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
})
</script>
<template>
  <section class="reading-summary" aria-label="Ultima lettura">
    <div class="reading-heading">
      <h2 class="eyebrow">Ultima lettura</h2>
      <time
        aria-label="Acquisizione della lettura"
        :datetime="new Date(reading.timestamp * 1000).toISOString()"
        >{{ dates.format(new Date(reading.timestamp * 1000)) }}</time
      >
    </div>
    <div class="metrics">
      <section class="metric detail-temperature" aria-label="Temperatura">
        <h3>Temperatura</h3>
        <p class="metric-value">
          <span>{{
            (precise ? numbers : temperatures).format(reading.temperature)
          }}</span
          ><span class="metric-unit">°C</span>
        </p>
      </section>
      <section class="metric detail-gravity" aria-label="Densità">
        <h3>Densità</h3>
        <p class="metric-value">
          <span>{{ reading.specific_gravity.toFixed(3) }}</span
          ><span class="metric-unit">SG</span>
        </p>
      </section>
      <section
        v-if="showBattery"
        class="metric detail-battery"
        aria-label="Batteria"
      >
        <h3>Batteria pillola</h3>
        <p class="metric-value">
          <span>{{
            precise
              ? numbers.format(reading.battery)
              : reading.battery.toFixed(0)
          }}</span
          ><span class="metric-unit">%</span>
        </p>
      </section>
    </div>
  </section>
</template>
