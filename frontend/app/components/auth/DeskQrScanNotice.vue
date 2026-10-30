<script setup>
import {
  QrCode,
  AlertCircle,
  User
} from 'lucide-vue-next'

defineProps({
  tokenError: {
    type: String,
    default: ''
  },
  isTokenExpired: {
    type: Boolean,
    default: false
  },
  darkMode: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['switch-to-login'])
</script>

<template>
  <div class="space-y-4 pt-1">
    <!-- Token Error / Expired Notice -->
    <div
      v-if="tokenError || isTokenExpired"
      class="p-3.5 rounded-2xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/60 text-amber-800 dark:text-amber-300 text-xs flex items-start gap-2.5"
    >
      <AlertCircle class="w-4 h-4 shrink-0 mt-0.5 text-amber-600 dark:text-amber-400" />
      <div class="leading-relaxed">
        <strong class="font-bold block mb-0.5">Registration Scan Expired or Invalid</strong>
        <span>{{ tokenError || 'The scanned QR code has timed out. Please scan the newly refreshed QR code displayed at the laundry desk.' }}</span>
      </div>
    </div>

    <!-- Dynamic QR Guidance Card -->
    <div
      :class="[
        'p-5 rounded-2xl border text-center transition-all',
        darkMode ? 'bg-[#10131a] border-slate-800' : 'bg-slate-50/90 border-slate-200'
      ]"
    >
      <div class="relative w-14 h-14 mx-auto mb-3 flex items-center justify-center rounded-2xl bg-sky-500/10 dark:bg-sky-400/10 text-sky-600 dark:text-sky-400 border border-sky-500/20">
        <QrCode class="w-7 h-7" />
        <span class="absolute -top-1 -right-1 flex h-3 w-3">
          <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-sky-400 opacity-75"></span>
          <span class="relative inline-flex rounded-full h-3 w-3 bg-sky-500"></span>
        </span>
      </div>

      <h3 class="text-sm font-bold text-slate-900 dark:text-white">
        Hostel Desk QR Required
      </h3>
      <p class="text-xs text-slate-500 dark:text-slate-400 mt-1 max-w-xs mx-auto leading-relaxed">
        To prevent unauthorized machine reservations, new resident registration is verified at the laundry station desk.
      </p>

      <!-- Step by Step instructions -->
      <div class="mt-4 space-y-2 text-left text-[11px] font-medium text-slate-600 dark:text-slate-300">
        <div class="flex items-center gap-2.5 p-2 rounded-xl bg-white/60 dark:bg-slate-800/50 border border-slate-200/60 dark:border-slate-700/60">
          <span class="w-5 h-5 rounded-full bg-sky-100 dark:bg-sky-950 text-sky-600 dark:text-sky-400 font-bold flex items-center justify-center text-[10px] shrink-0">1</span>
          <span>Visit your hostel laundry room or reception desk.</span>
        </div>

        <div class="flex items-center gap-2.5 p-2 rounded-xl bg-white/60 dark:bg-slate-800/50 border border-slate-200/60 dark:border-slate-700/60">
          <span class="w-5 h-5 rounded-full bg-sky-100 dark:bg-sky-950 text-sky-600 dark:text-sky-400 font-bold flex items-center justify-center text-[10px] shrink-0">2</span>
          <span>Scan the live 1-minute rotating QR code on the desk tablet screen.</span>
        </div>

        <div class="flex items-center gap-2.5 p-2 rounded-xl bg-white/60 dark:bg-slate-800/50 border border-slate-200/60 dark:border-slate-700/60">
          <span class="w-5 h-5 rounded-full bg-sky-100 dark:bg-sky-950 text-sky-600 dark:text-sky-400 font-bold flex items-center justify-center text-[10px] shrink-0">3</span>
          <span>Your registration form will unlock with 5 minutes to set your password.</span>
        </div>
      </div>

      <!-- Return to Login Button -->
      <button
        type="button"
        @click="emit('switch-to-login')"
        class="w-full mt-4 py-2.5 px-4 rounded-xl text-xs font-bold transition-all bg-sky-600 text-white hover:bg-sky-500 shadow-xs flex items-center justify-center gap-2 cursor-pointer"
      >
        <User class="w-3.5 h-3.5" />
        <span>Already Registered? Sign In</span>
      </button>
    </div>
  </div>
</template>
