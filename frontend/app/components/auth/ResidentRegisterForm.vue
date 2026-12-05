<script setup>
import { ref } from 'vue'
import {
  Building2,
  ArrowRight,
  Eye,
  EyeOff,
  Phone,
  ShieldCheck,
  Clock,
  Sparkles
} from 'lucide-vue-next'

const props = defineProps({
  availableHostels: {
    type: Array,
    default: () => []
  },
  selectedHostelId: {
    type: String,
    default: ''
  },
  isLoading: {
    type: Boolean,
    default: false
  },
  requireQrOnboarding: {
    type: Boolean,
    default: false
  },
  isTokenValid: {
    type: Boolean,
    default: false
  },
  formattedTimeRemaining: {
    type: String,
    default: '05:00'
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

const emit = defineEmits([
  'submit-register',
  'select-hostel',
  'switch-to-login'
])

const studentName = ref('')
const studentRoom = ref('')
const studentPhone = ref('')
const studentPassword = ref('')
const showPassword = ref(false)

const handleSubmit = () => {
  emit('submit-register', {
    name: studentName.value.trim(),
    room_number: studentRoom.value.trim().toUpperCase(),
    phone: studentPhone.value.trim() || undefined,
    password: studentPassword.value,
    hostel_id: props.selectedHostelId
  })
}
</script>

<template>
  <div class="space-y-3.5 pt-1">
    <!-- Verified QR Banner with Active Countdown (shown only if QR is enforced and valid) -->
    <div
      v-if="requireQrOnboarding && isTokenValid"
      class="p-3.5 rounded-2xl border transition-colors bg-emerald-50/70 dark:bg-emerald-950/30 border-emerald-200 dark:border-emerald-800/60"
    >
      <div class="flex items-center justify-between gap-2 mb-1">
        <span class="inline-flex items-center gap-1.5 text-xs font-bold text-emerald-700 dark:text-emerald-300">
          <ShieldCheck class="w-4 h-4" />
          <span>Hostel Desk Scan Verified</span>
        </span>
        <!-- Session Countdown Pill -->
        <span class="inline-flex items-center gap-1 text-[11px] font-mono font-bold px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-900/60 text-emerald-800 dark:text-emerald-200 border border-emerald-300/50 dark:border-emerald-700/50">
          <Clock class="w-3 h-3 text-emerald-600 dark:text-emerald-400 animate-pulse" />
          <span>{{ formattedTimeRemaining }}</span>
        </span>
      </div>
      <p class="text-[11px] text-emerald-800/80 dark:text-emerald-300/80">
        Locked to <strong class="text-emerald-900 dark:text-emerald-100">{{ verifiedHostel || hostelName }}</strong> laundry hub.
      </p>
    </div>

    <!-- Open Sign-up Friendly Notice (shown when QR is not enforced) -->
    <div
      v-else
      class="p-3 rounded-2xl border bg-sky-50/60 dark:bg-sky-950/30 border-sky-200/70 dark:border-sky-800/50 flex items-center gap-2.5 text-xs text-sky-800 dark:text-sky-300"
    >
      <Sparkles class="w-4 h-4 shrink-0 text-sky-600 dark:text-sky-400" />
      <span>Instant Resident Registration • Select your hostel and room below.</span>
    </div>

    <form @submit.prevent="handleSubmit" class="space-y-3">
      <!-- Hostel Selection -->
      <div>
        <label class="text-[11px] font-bold text-slate-500 dark:text-slate-400 block mb-1" for="residentregisterform-f1">
          Hostel / Residence Hall
        </label>
        <div class="relative">
          <select id="residentregisterform-f1"
            :value="selectedHostelId"
            @change="emit('select-hostel', $event.target.value)"
            required
            class="w-full px-3.5 py-2.5 rounded-xl border text-xs font-medium transition focus:outline-none focus:ring-2 focus:ring-sky-500/20 appearance-none pr-8 cursor-pointer"
            :class="darkMode ? 'bg-[#0c0e14] border-slate-700/80 text-white focus:border-sky-500' : 'bg-slate-50/80 border-slate-200 text-slate-900 focus:border-sky-500'"
          >
            <option v-for="h in availableHostels" :key="h.id" :value="h.id">
              {{ h.name }}
            </option>
          </select>
          <Building2 class="w-3.5 h-3.5 absolute right-3 top-3 text-slate-400 pointer-events-none" />
        </div>
      </div>

      <!-- Full Name -->
      <div>
        <label class="text-[11px] font-bold text-slate-500 dark:text-slate-400 block mb-1" for="residentregisterform-f2">
          Full Resident Name
        </label>
        <input id="residentregisterform-f2"
          v-model="studentName"
          type="text"
          required
          placeholder="e.g. Akshat Dhaundiyal"
          :class="[
            'w-full px-3.5 py-2.5 rounded-xl border text-xs font-medium transition focus:outline-none focus:ring-2 focus:ring-sky-500/20',
            darkMode
              ? 'bg-[#0c0e14] border-slate-700/80 text-white placeholder-slate-600 focus:border-sky-500'
              : 'bg-slate-50/80 border-slate-200 text-slate-900 placeholder-slate-400 focus:border-sky-500'
          ]"
        />
      </div>

      <!-- Room Number -->
      <div>
        <label class="text-[11px] font-bold text-slate-500 dark:text-slate-400 block mb-1" for="residentregisterform-f3">
          Room Number
        </label>
        <input id="residentregisterform-f3"
          v-model="studentRoom"
          type="text"
          required
          placeholder="e.g. 214 or B-214"
          :class="[
            'w-full px-3.5 py-2.5 rounded-xl border text-xs font-medium uppercase transition focus:outline-none focus:ring-2 focus:ring-sky-500/20',
            darkMode
              ? 'bg-[#0c0e14] border-slate-700/80 text-white placeholder-slate-600 focus:border-sky-500'
              : 'bg-slate-50/80 border-slate-200 text-slate-900 placeholder-slate-400 focus:border-sky-500'
          ]"
        />
      </div>

      <!-- Mobile Phone (For Cycle WhatsApp/SMS Alerts) -->
      <div>
        <label class="text-[11px] font-bold text-slate-500 dark:text-slate-400 block mb-1" for="residentregisterform-f4">
          Mobile Phone Number <span class="font-normal text-slate-400">(Optional • for cycle alerts)</span>
        </label>
        <div class="relative">
          <input id="residentregisterform-f4"
            v-model="studentPhone"
            type="tel"
            placeholder="e.g. 9876543210"
            :class="[
              'w-full px-3.5 py-2.5 rounded-xl border text-xs font-medium transition focus:outline-none focus:ring-2 focus:ring-sky-500/20',
              darkMode
                ? 'bg-[#0c0e14] border-slate-700/80 text-white placeholder-slate-600 focus:border-sky-500'
                : 'bg-slate-50/80 border-slate-200 text-slate-900 placeholder-slate-400 focus:border-sky-500'
            ]"
          />
          <Phone class="w-3.5 h-3.5 text-slate-400 absolute right-3 top-3 pointer-events-none" />
        </div>
      </div>

      <!-- Password -->
      <div>
        <div class="flex items-center justify-between mb-1">
          <label class="text-[11px] font-bold text-slate-500 dark:text-slate-400 block" for="residentregisterform-f5">
            Create Password
          </label>
        </div>
        <div class="relative">
          <input id="residentregisterform-f5"
            v-model="studentPassword"
            :type="showPassword ? 'text' : 'password'"
            required
            placeholder="••••••••"
            :class="[
              'w-full px-3.5 py-2.5 rounded-xl border text-xs font-medium transition focus:outline-none focus:ring-2 focus:ring-sky-500/20 pr-10',
              darkMode
                ? 'bg-[#0c0e14] border-slate-700/80 text-white placeholder-slate-600 focus:border-sky-500'
                : 'bg-slate-50/80 border-slate-200 text-slate-900 placeholder-slate-400 focus:border-sky-500'
            ]"
          />
          <button
            type="button"
            @click="showPassword = !showPassword"
            class="absolute right-3 top-2.5 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 cursor-pointer"
          >
            <EyeOff v-if="showPassword" class="w-4 h-4" />
            <Eye v-else class="w-4 h-4" />
          </button>
        </div>
      </div>

      <!-- Submit Button -->
      <button
        type="submit"
        :disabled="isLoading"
        class="w-full mt-2 py-3 rounded-xl text-xs font-bold transition-all bg-emerald-600 text-white hover:bg-emerald-500 shadow-md disabled:opacity-50 flex items-center justify-center gap-2 cursor-pointer"
      >
        <span>{{ isLoading ? 'Registering Account...' : 'Complete Resident Registration' }}</span>
        <ArrowRight class="w-3.5 h-3.5" />
      </button>
    </form>

    <div class="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 text-center">
      <p class="text-[11px] text-slate-500 dark:text-slate-400">
        Already registered?
        <button
          type="button"
          @click="emit('switch-to-login')"
          class="text-sky-600 dark:text-sky-400 font-bold hover:underline ml-1 cursor-pointer"
        >
          Sign In to Room
        </button>
      </p>
    </div>
  </div>
</template>
