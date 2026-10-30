<script setup>
import {
  Clock,
  User
} from 'lucide-vue-next'

const props = defineProps({
  registrationData: {
    type: Object,
    default: () => ({})
  },
  verifiedHostel: {
    type: String,
    default: ''
  },
  hostelName: {
    type: String,
    default: ''
  },
  darkMode: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['return-to-login'])

const handleReturn = () => {
  emit('return-to-login', props.registrationData?.room_number || '')
}
</script>

<template>
  <div class="space-y-4 pt-1">
    <div
      :class="[
        'p-5 rounded-2xl border text-center transition-all',
        darkMode ? 'bg-[#10131a] border-slate-800' : 'bg-slate-50/90 border-slate-200'
      ]"
    >
      <div class="relative w-14 h-14 mx-auto mb-3 flex items-center justify-center rounded-2xl bg-amber-500/10 dark:bg-amber-400/10 text-amber-600 dark:text-amber-400 border border-amber-500/20">
        <Clock class="w-7 h-7 animate-pulse" />
        <span class="absolute -top-1 -right-1 flex h-3 w-3">
          <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-amber-400 opacity-75"></span>
          <span class="relative inline-flex rounded-full h-3 w-3 bg-amber-500"></span>
        </span>
      </div>

      <div class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-bold bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300 border border-amber-300/60 dark:border-amber-700/60 mb-2">
        <span>Pending Administrator Approval</span>
      </div>

      <h3 class="text-base font-bold text-slate-900 dark:text-white">
        Registration Request Sent!
      </h3>
      <p class="text-xs text-slate-500 dark:text-slate-400 mt-1 max-w-xs mx-auto leading-relaxed">
        Your room registration has been submitted to the hostel administrator for review.
      </p>

      <!-- Resident Request Summary Card -->
      <div class="mt-4 p-3.5 rounded-xl text-left text-xs space-y-2 bg-white/70 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-700/70">
        <div class="flex items-center justify-between">
          <span class="text-slate-400 font-medium">Resident:</span>
          <span class="font-bold text-slate-800 dark:text-slate-100">{{ registrationData?.name }}</span>
        </div>
        <div class="flex items-center justify-between">
          <span class="text-slate-400 font-medium">Room Number:</span>
          <span class="font-bold font-mono text-sky-600 dark:text-sky-400">{{ registrationData?.room_number }}</span>
        </div>
        <div v-if="registrationData?.phone" class="flex items-center justify-between">
          <span class="text-slate-400 font-medium">Mobile:</span>
          <span class="font-medium text-slate-700 dark:text-slate-200">{{ registrationData?.phone }}</span>
        </div>
        <div class="flex items-center justify-between">
          <span class="text-slate-400 font-medium">Assigned Hostel:</span>
          <span class="font-semibold text-slate-700 dark:text-slate-300">{{ registrationData?.hostel || verifiedHostel || hostelName }}</span>
        </div>
      </div>

      <p class="text-[11px] text-slate-400 dark:text-slate-500 mt-3 leading-relaxed">
        Once the administrator approves your room request, you will be able to sign in immediately using your password.
      </p>

      <!-- Return to Login Button -->
      <button
        type="button"
        @click="handleReturn"
        class="w-full mt-4 py-2.5 px-4 rounded-xl text-xs font-bold transition-all bg-sky-600 text-white hover:bg-sky-500 shadow-xs flex items-center justify-center gap-2 cursor-pointer"
      >
        <User class="w-3.5 h-3.5" />
        <span>Return to Resident Sign In</span>
      </button>
    </div>
  </div>
</template>
