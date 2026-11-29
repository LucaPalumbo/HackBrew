<script setup lang="ts">
import { onMounted, ref } from 'vue'

const props = defineProps<{
  label: string
  name: string
  saving: boolean
  unavailable?: string
  error: string
}>()
const emit = defineEmits<{ confirm: []; cancel: [] }>()
const cancelButton = ref<HTMLButtonElement>()

function cancel() {
  if (!props.saving) emit('cancel')
}

onMounted(() => cancelButton.value?.focus())
</script>

<template>
  <div
    class="registry-removal"
    role="group"
    :aria-label="label"
    @keydown.esc.stop.prevent="cancel"
  >
    <p>Rimuovere {{ name }}? Lo storico verrà conservato.</p>
    <p v-if="unavailable" role="status">{{ unavailable }}</p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <div class="registry-removal-actions">
      <button
        type="button"
        class="registry-removal-confirm"
        :disabled="saving || Boolean(unavailable)"
        @click="emit('confirm')"
      >
        {{ saving ? 'Rimozione…' : 'Conferma rimozione' }}
      </button>
      <button
        ref="cancelButton"
        type="button"
        :disabled="saving"
        @click="cancel"
      >
        Annulla
      </button>
    </div>
  </div>
</template>
