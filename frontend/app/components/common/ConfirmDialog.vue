<script setup>
// Styled replacement for window.confirm/prompt: optional text input, inline error, keyboard friendly
const props = defineProps({
  open: { type: Boolean, default: false },
  title: { type: String, required: true },
  message: { type: String, default: '' },
  confirmLabel: { type: String, default: 'Confirm' },
  danger: { type: Boolean, default: false },
  inputLabel: { type: String, default: '' },
  inputType: { type: String, default: 'text' },
  inputDefault: { type: String, default: '' },
  busy: { type: Boolean, default: false },
  error: { type: String, default: '' }
})
const emit = defineEmits(['confirm', 'cancel'])

const value = ref('')
const inputId = useId()
watch(() => props.open, (isOpen) => {
  if (isOpen) value.value = props.inputDefault
})
</script>

<template>
  <div
    v-if="open"
    v-dialog="{ close: () => emit('cancel'), label: title }"
    class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60"
    @click.self="emit('cancel')"
  >
    <form
      class="w-full max-w-sm rounded-2xl p-5 border space-y-4 shadow-2xl bg-white text-slate-900 border-slate-200 dark:bg-[#121824] dark:text-white dark:border-white/10"
      @submit.prevent="emit('confirm', value)"
    >
      <h3 class="text-base font-bold">{{ title }}</h3>
      <p v-if="message" class="text-sm text-slate-600 dark:text-slate-300">{{ message }}</p>

      <div v-if="inputLabel">
        <label :for="inputId" class="block text-sm font-semibold mb-1">{{ inputLabel }}</label>
        <input
          :id="inputId"
          v-model="value"
          :type="inputType"
          autocomplete="off"
          class="w-full px-3 py-2 rounded-xl border text-sm bg-slate-50 border-slate-300 text-slate-900 dark:bg-[#0a0e17] dark:border-white/15 dark:text-white"
        />
      </div>

      <p v-if="error" role="alert" class="text-sm font-semibold text-rose-700 dark:text-rose-400">{{ error }}</p>

      <div class="flex justify-end gap-2">
        <button
          type="button"
          class="px-4 py-2 rounded-xl text-sm font-semibold border border-slate-300 text-slate-700 hover:bg-slate-100 dark:border-white/15 dark:text-slate-200 dark:hover:bg-white/5"
          @click="emit('cancel')"
        >
          Cancel
        </button>
        <button
          type="submit"
          :disabled="busy"
          :class="[
            'px-4 py-2 rounded-xl text-sm font-bold text-white disabled:opacity-60',
            danger ? 'bg-rose-700 hover:bg-rose-800' : 'bg-sky-700 hover:bg-sky-800'
          ]"
        >
          {{ busy ? 'Working…' : confirmLabel }}
        </button>
      </div>
    </form>
  </div>
</template>
