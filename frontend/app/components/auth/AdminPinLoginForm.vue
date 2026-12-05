<script setup>
import { ref } from 'vue'
import {
  KeyRound,
  Lock,
  Eye,
  EyeOff,
  User
} from 'lucide-vue-next'

defineProps({
  isLoading: {
    type: Boolean,
    default: false
  },
  darkMode: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits([
  'submit-admin',
  'switch-to-resident'
])

const adminPin = ref('')
const showAdminPin = ref(false)

const handleSubmit = () => {
  emit('submit-admin', adminPin.value.trim())
}
</script>

<template>
  <div class="space-y-4">
    <div class="p-3.5 rounded-2xl bg-emerald-50/80 dark:bg-emerald-950/20 border border-emerald-200/60 dark:border-emerald-900/40 text-xs text-emerald-800 dark:text-emerald-300">
      <div class="font-bold flex items-center gap-1.5 mb-1">
        <KeyRound class="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
        <span>Operator Security PIN</span>
      </div>
      <p class="leading-relaxed font-normal text-[11px]">
        Access telemetry threshold calibrations, physical QR onboarding station, and resident registry.
      </p>
    </div>

    <form @submit.prevent="handleSubmit" class="space-y-4">
      <div>
        <label class="text-[11px] font-bold text-slate-500 dark:text-slate-400 block mb-1" for="adminpinloginform-f1">
          Admin Console PIN
        </label>
        <div class="relative">
          <input id="adminpinloginform-f1"
            v-model="adminPin"
            :type="showAdminPin ? 'text' : 'password'"
            maxlength="64"
            required
            placeholder="••••"
            autofocus
            :class="[
              'w-full text-center tracking-[0.6em] text-lg font-mono py-2.5 rounded-xl border transition focus:outline-none focus:ring-2 focus:ring-emerald-500/20',
              darkMode
                ? 'bg-[#0c0e14] border-slate-700/80 text-white placeholder-slate-600 focus:border-emerald-500'
                : 'bg-slate-50/80 border-slate-200 text-slate-900 placeholder-slate-400 focus:border-emerald-500'
            ]"
          />
          <button
            type="button"
            @click="showAdminPin = !showAdminPin"
            class="absolute right-3 top-3 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 cursor-pointer"
          >
            <EyeOff v-if="showAdminPin" class="w-4 h-4" />
            <Eye v-else class="w-4 h-4" />
          </button>
        </div>
      </div>

      <button
        type="submit"
        :disabled="isLoading || !adminPin"
        class="w-full py-3 rounded-xl text-xs font-bold transition-all bg-emerald-600 text-white hover:bg-emerald-500 shadow-md disabled:opacity-50 flex items-center justify-center gap-2 cursor-pointer"
      >
        <Lock class="w-3.5 h-3.5" />
        <span>{{ isLoading ? 'Verifying PIN...' : 'Unlock Operator Console' }}</span>
      </button>

      <div class="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 text-center">
        <button
          type="button"
          @click="emit('switch-to-resident')"
          class="text-[11px] text-slate-400 hover:text-sky-600 dark:hover:text-sky-400 font-semibold transition inline-flex items-center gap-1 cursor-pointer"
        >
          <User class="w-3 h-3 text-sky-500" />
          <span>Hostel Resident? Switch to Resident Login →</span>
        </button>
      </div>
    </form>
  </div>
</template>
