<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import {
  Globe,
  Clock,
  RotateCcw,
  Check,
  AlertCircle
} from 'lucide-vue-next'

const props = defineProps({
  adminPin: {
    type: String,
    default: ''
  },
  darkMode: {
    type: Boolean,
    default: false
  }
})

// Timezone Composable
const {
  selectedTimezone,
  is24Hour,
  availablePresets,
  defaultTimezone,
  isValidTimezone,
  setTimezone,
  setTimeFormat,
  resetToDefault: resetTimezoneDefault,
  formatDate,
  formatTimeWithSeconds,
  getTimezoneAbbr,
  getTimezoneOffsetStr
} = useAppTimezone()

const customTimezoneInput = ref('')
const customTzError = ref('')
const showTimezoneSavedFeedback = ref(false)
let tzFeedbackTimer = null

const triggerTimezoneSavedNotice = () => {
  if (tzFeedbackTimer) clearTimeout(tzFeedbackTimer)
  showTimezoneSavedFeedback.value = true
  tzFeedbackTimer = setTimeout(() => {
    showTimezoneSavedFeedback.value = false
  }, 2500)
}

const syncTimezoneToBackend = async (tz) => {
  if (!props.adminPin) return
  try {
    const config = useRuntimeConfig()
    const apiBase = config.public?.apiBaseUrl || 'http://localhost:8000'
    await $fetch(`${apiBase}/api/admin/settings`, {
      method: 'POST',
      headers: { 'X-Admin-PIN': props.adminPin },
      body: { timezone: tz }
    })
  } catch (err) {
    console.error('Failed to sync timezone to backend:', err)
  }
}

const handlePresetChange = async (event) => {
  const tz = event.target.value
  if (tz) {
    customTzError.value = ''
    setTimezone(tz)
    triggerTimezoneSavedNotice()
    await syncTimezoneToBackend(tz)
  }
}

const handleApplyCustomTimezone = async () => {
  customTzError.value = ''
  const tz = customTimezoneInput.value.trim()
  if (!tz) return
  if (!isValidTimezone(tz)) {
    customTzError.value = `Invalid IANA timezone: "${tz}". Examples: "America/New_York", "Asia/Kathmandu", "Europe/Rome".`
    return
  }
  setTimezone(tz)
  triggerTimezoneSavedNotice()
  await syncTimezoneToBackend(tz)
  customTimezoneInput.value = ''
}

const handleToggle24Hour = (is24) => {
  setTimeFormat(is24)
  triggerTimezoneSavedNotice()
}

const handleResetTimezone = async () => {
  resetTimezoneDefault()
  customTimezoneInput.value = ''
  customTzError.value = ''
  triggerTimezoneSavedNotice()
  await syncTimezoneToBackend(defaultTimezone)
}

// Live Regional Clock Preview
const liveClockTime = ref('')
const liveClockDate = ref('')
let clockInterval = null

const refreshLiveClock = () => {
  const now = new Date()
  liveClockTime.value = formatTimeWithSeconds(now)
  liveClockDate.value = formatDate(now)
}

onMounted(() => {
  refreshLiveClock()
  clockInterval = setInterval(refreshLiveClock, 1000)
})

onUnmounted(() => {
  if (clockInterval) clearInterval(clockInterval)
})
</script>

<template>
  <div
    :class="[
      'rounded-3xl p-6 border space-y-6 transition-all',
      darkMode ? 'bg-[#121824] border-white/10' : 'bg-white border-slate-200 shadow-xs'
    ]"
  >
    <!-- Header -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b pb-4" :class="darkMode ? 'border-white/10' : 'border-slate-100'">
      <div class="flex items-center gap-3">
        <div class="w-10 h-10 rounded-2xl bg-gradient-to-tr from-amber-500 to-rose-600 flex items-center justify-center text-white shadow-sm">
          <Globe class="w-5 h-5" />
        </div>
        <div>
          <h3 class="text-sm font-bold" :class="darkMode ? 'text-white' : 'text-slate-900'">
            Timezone and clock
          </h3>
          <p class="text-[11px] font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
            Default standard is <strong class="text-amber-500">IST (Asia/Kolkata • UTC+05:30)</strong>. All telemetry readings, booking starts, and queue times auto-convert to this timezone.
          </p>
        </div>
      </div>

      <div class="flex items-center gap-2">
        <transition name="fade">
          <span
            v-if="showTimezoneSavedFeedback"
            class="px-3 py-1 rounded-full text-[11px] font-mono font-bold bg-emerald-500/15 text-emerald-500 border border-emerald-500/30 flex items-center gap-1.5"
          >
            <Check class="w-3.5 h-3.5" /> Timezone Updated ✓
          </span>
        </transition>

        <button
          @click="handleResetTimezone"
          class="px-3.5 py-1.5 border font-mono font-bold text-xs rounded-xl transition flex items-center gap-1.5 active:scale-95 cursor-pointer"
          :class="darkMode ? 'border-white/10 text-slate-400 hover:text-white hover:bg-slate-800' : 'border-slate-200 text-slate-600 hover:text-slate-900 hover:bg-slate-100'"
          title="Reset to default IST (Asia/Kolkata)"
        >
          <RotateCcw class="w-3 h-3" />
          <span>Reset to IST</span>
        </button>
      </div>
    </div>

    <!-- Controls Grid -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
      <!-- Preset Dropdown (col-span-7) -->
      <div class="lg:col-span-7 space-y-4 p-5 rounded-2xl border" :class="darkMode ? 'bg-[#0a0e17] border-white/10' : 'bg-slate-50 border-slate-200/80'">
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-2">
            <Clock class="w-4 h-4 text-amber-500" />
            <span class="text-xs font-mono font-bold uppercase tracking-wider text-slate-800 dark:text-slate-200">
              Active Timezone Selection
            </span>
          </div>
          <span class="text-[10px] font-mono font-bold px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-500 border border-amber-500/30">
            {{ getTimezoneAbbr() }} • {{ getTimezoneOffsetStr() }}
          </span>
        </div>

        <!-- Timezone Preset Dropdown -->
        <div>
          <label class="text-[11px] font-mono font-bold block mb-1.5" :class="darkMode ? 'text-slate-300' : 'text-slate-700'" for="timezonesettingssection-f1">
            Select Preset Region (Default: IST)
          </label>
          <select id="timezonesettingssection-f1"
            :value="selectedTimezone"
            @change="handlePresetChange"
            class="w-full px-3.5 py-2.5 rounded-xl border text-xs font-mono focus:outline-none focus:border-amber-500 transition cursor-pointer"
            :class="darkMode ? 'bg-[#121824] border-white/10 text-white' : 'bg-white border-slate-300 text-slate-900'"
          >
            <option v-for="preset in availablePresets" :key="preset.value" :value="preset.value">
              {{ preset.label }}
            </option>
          </select>
        </div>

        <!-- Custom IANA Timezone Input -->
        <div>
          <label class="text-[11px] font-mono font-bold block mb-1.5" :class="darkMode ? 'text-slate-300' : 'text-slate-700'" for="timezonesettingssection-f2">
            Or Enter Custom IANA Timezone Identifier
          </label>
          <div class="flex items-center gap-2">
            <input id="timezonesettingssection-f2"
              v-model="customTimezoneInput"
              type="text"
              placeholder="e.g. America/Toronto, Asia/Kathmandu, Pacific/Auckland"
              @keyup.enter="handleApplyCustomTimezone"
              class="flex-1 px-3.5 py-2 rounded-xl border text-xs font-mono focus:outline-none focus:border-amber-500 transition"
              :class="darkMode ? 'bg-[#121824] border-white/10 text-white placeholder-zinc-600' : 'bg-white border-slate-300 text-slate-900 placeholder-slate-400'"
            />
            <button
              @click="handleApplyCustomTimezone"
              class="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 hover:bg-amber-400 font-mono font-bold text-xs transition active:scale-95 shrink-0 cursor-pointer"
            >
              Apply
            </button>
          </div>
          <p v-if="customTzError" class="text-[11px] font-mono text-rose-500 mt-1 flex items-center gap-1">
            <AlertCircle class="w-3 h-3 shrink-0" /> {{ customTzError }}
          </p>
        </div>

        <!-- 12h / 24h Clock Format Switch -->
        <div class="flex items-center justify-between pt-2 border-t" :class="darkMode ? 'border-white/5' : 'border-slate-200/60'">
          <div>
            <span class="text-xs font-mono font-bold block" :class="darkMode ? 'text-slate-200' : 'text-slate-800'">
              Clock Display Format
            </span>
            <span class="text-[10px] font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
              Choose 12-hour (AM/PM) or 24-hour military clock
            </span>
          </div>
          <div class="flex items-center gap-1 p-1 rounded-xl border" :class="darkMode ? 'bg-[#121824] border-white/10' : 'bg-white border-slate-200'">
            <button
              @click="handleToggle24Hour(false)"
              class="px-3 py-1 text-xs font-mono font-bold rounded-lg transition cursor-pointer"
              :class="!is24Hour ? (darkMode ? 'bg-amber-500 text-slate-950' : 'bg-slate-900 text-white shadow-xs') : (darkMode ? 'text-slate-400 hover:text-white' : 'text-slate-600 hover:text-slate-900')"
            >
              12-Hour
            </button>
            <button
              @click="handleToggle24Hour(true)"
              class="px-3 py-1 text-xs font-mono font-bold rounded-lg transition cursor-pointer"
              :class="is24Hour ? (darkMode ? 'bg-amber-500 text-slate-950' : 'bg-slate-900 text-white shadow-xs') : (darkMode ? 'text-slate-400 hover:text-white' : 'text-slate-600 hover:text-slate-900')"
            >
              24-Hour
            </button>
          </div>
        </div>
      </div>

      <!-- Live Regional Clock Preview (col-span-5) -->
      <div class="lg:col-span-5 p-5 rounded-2xl border flex flex-col justify-between" :class="darkMode ? 'bg-[#0a0e17] border-white/10' : 'bg-gradient-to-br from-amber-500/5 via-slate-50 to-slate-50 border-slate-200/80'">
        <div>
          <div class="flex items-center gap-2 mb-2">
            <span class="w-2 h-2 rounded-full bg-emerald-500 animate-ping" />
            <span class="text-[11px] font-mono font-bold uppercase tracking-wider text-amber-600 dark:text-amber-400">
              Live Regional Clock Preview
            </span>
          </div>

          <!-- Big Live Time Display -->
          <div class="my-4">
            <div class="text-3xl sm:text-4xl font-black font-mono tracking-tight text-slate-900 dark:text-white tabular-nums">
              {{ liveClockTime }}
            </div>
            <div class="text-xs font-mono font-bold text-slate-500 dark:text-slate-400 mt-1">
              {{ liveClockDate }}
            </div>
          </div>
        </div>

        <!-- Timezone Details Summary -->
        <div class="space-y-2 pt-4 border-t" :class="darkMode ? 'border-white/10' : 'border-slate-200/80'">
          <div class="flex justify-between text-xs font-mono">
            <span :class="darkMode ? 'text-slate-400' : 'text-slate-500'">Active IANA Zone:</span>
            <span class="font-bold text-amber-500 truncate max-w-[180px]">{{ selectedTimezone }}</span>
          </div>
          <div class="flex justify-between text-xs font-mono">
            <span :class="darkMode ? 'text-slate-400' : 'text-slate-500'">UTC Offset:</span>
            <span class="font-bold" :class="darkMode ? 'text-slate-200' : 'text-slate-700'">{{ getTimezoneOffsetStr() }}</span>
          </div>
          <div class="flex justify-between text-xs font-mono">
            <span :class="darkMode ? 'text-slate-400' : 'text-slate-500'">Applies To:</span>
            <span class="font-bold text-emerald-500">All Cloud & Local Events</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
