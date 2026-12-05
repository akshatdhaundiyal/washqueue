<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import {
  QrCode,
  RefreshCw,
  Copy,
  Check,
  Maximize2
} from 'lucide-vue-next'
import QRCode from 'qrcode'
import AdminQrKioskModal from '~/components/admin/AdminQrKioskModal.vue'

const props = defineProps({
  adminPin: {
    type: String,
    default: ''
  },
  darkMode: {
    type: Boolean,
    default: false
  },
  hostelName: {
    type: String,
    default: ''
  }
})

const emit = defineEmits(['policy-changed'])

// QR State
const qrData = ref(null)
const qrSecondsRemaining = ref(60)
const qrLoading = ref(false)
const qrSvgPreview = ref('')
const customBaseUrl = ref('')
const isKioskOpen = ref(false)
const qrCopied = ref(false)
let qrTickerInterval = null

// QR Policy State
const requireQrOnboarding = ref(false)
const qrPolicyUpdating = ref(false)

const fetchOnboardingQr = async () => {
  if (!props.adminPin) return
  qrLoading.value = true
  try {
    const config = useRuntimeConfig()
    const apiBase = config.public?.apiBaseUrl || 'http://localhost:8000'
    const query = customBaseUrl.value.trim() ? `?base_url=${encodeURIComponent(customBaseUrl.value.trim())}` : ''
    const data = await $fetch(`${apiBase}/api/admin/onboarding-qr${query}`, {
      headers: { 'X-Admin-PIN': props.adminPin }
    })
    qrData.value = data
    qrSecondsRemaining.value = data.ttl_seconds || 60
    
    // Generate inline SVG
    qrSvgPreview.value = await QRCode.toString(data.default_url, {
      type: 'svg',
      margin: 1,
      color: {
        dark: props.darkMode ? '#ffffff' : '#0f172a',
        light: '#00000000'
      }
    })
  } catch (err) {
    console.error('Failed to fetch onboarding QR:', err)
  } finally {
    qrLoading.value = false
  }
}

const copyQrUrl = async () => {
  if (!qrData.value?.default_url) return
  try {
    await navigator.clipboard.writeText(qrData.value.default_url)
    qrCopied.value = true
    setTimeout(() => { qrCopied.value = false }, 2000)
  } catch (e) {}
}

const startQrRotationTicker = () => {
  if (qrTickerInterval) clearInterval(qrTickerInterval)
  qrTickerInterval = setInterval(() => {
    if (qrSecondsRemaining.value > 1) {
      qrSecondsRemaining.value--
    } else {
      fetchOnboardingQr()
    }
  }, 1000)
}

const fetchSystemSettings = async () => {
  try {
    const config = useRuntimeConfig()
    const apiBase = config.public?.apiBaseUrl || 'http://localhost:8000'
    const data = await $fetch(`${apiBase}/api/admin/settings`, {
      headers: props.adminPin ? { 'X-Admin-PIN': props.adminPin } : {}
    })
    if (data) {
      requireQrOnboarding.value = !!data.require_qr_onboarding
    }
  } catch (err) {
    console.error('Failed to fetch system settings:', err)
  }
}

const toggleQrEnforcement = async () => {
  if (!props.adminPin || qrPolicyUpdating.value) return
  qrPolicyUpdating.value = true
  try {
    const config = useRuntimeConfig()
    const apiBase = config.public?.apiBaseUrl || 'http://localhost:8000'
    const nextVal = !requireQrOnboarding.value
    await $fetch(`${apiBase}/api/admin/settings`, {
      method: 'POST',
      headers: { 'X-Admin-PIN': props.adminPin },
      body: { require_qr_onboarding: nextVal }
    })
    requireQrOnboarding.value = nextVal
    emit('policy-changed', nextVal)
  } catch (err) {
    console.error('Failed to update QR enforcement policy:', err)
  } finally {
    qrPolicyUpdating.value = false
  }
}

onMounted(() => {
  fetchOnboardingQr()
  startQrRotationTicker()
  fetchSystemSettings()
})

onUnmounted(() => {
  if (qrTickerInterval) clearInterval(qrTickerInterval)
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
        <div class="w-10 h-10 rounded-2xl bg-gradient-to-tr from-purple-500 to-indigo-600 flex items-center justify-center text-white shadow-sm">
          <QrCode class="w-5 h-5" />
        </div>
        <div>
          <h3 class="text-sm font-bold" :class="darkMode ? 'text-white' : 'text-slate-900'">
            Resident sign-up QR code
          </h3>
          <p class="text-[11px] font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
            Hostel reception desk kiosk display. Live rotating 1-minute cryptographic QR tokens.
          </p>
        </div>
      </div>

      <div class="flex items-center gap-2">
        <button
          @click="isKioskOpen = true"
          class="px-3.5 py-1.5 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white font-mono font-bold text-xs rounded-xl transition flex items-center gap-1.5 shadow-sm cursor-pointer active:scale-95"
          title="Open Fullscreen Reception Desk Kiosk Mode"
        >
          <Maximize2 class="w-3.5 h-3.5" />
          <span>Launch Kiosk Screen</span>
        </button>
      </div>
    </div>

    <!-- Policy Toggle Strip -->
    <div
      class="p-4 rounded-2xl border flex flex-col sm:flex-row sm:items-center justify-between gap-3"
      :class="darkMode ? 'bg-[#0a0e17] border-white/10' : 'bg-slate-50 border-slate-200/80'"
    >
      <div class="space-y-0.5">
        <div class="flex items-center gap-2">
          <span class="text-xs font-mono font-bold" :class="darkMode ? 'text-white' : 'text-slate-900'">
            Require Physical Desk QR for Registration
          </span>
          <span
            class="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold"
            :class="requireQrOnboarding ? 'bg-purple-500/15 text-purple-400 border border-purple-500/30' : 'bg-emerald-500/15 text-emerald-500 border border-emerald-500/30'"
          >
            {{ requireQrOnboarding ? 'Enforced (QR Required)' : 'Open (Hostel Dropdown)' }}
          </span>
        </div>
        <p class="text-[11px] font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
          When OFF (default), residents can sign up directly by selecting their hostel. When ON, students must scan the physical desk QR to register.
        </p>
      </div>

      <button
        @click="toggleQrEnforcement"
        :disabled="qrPolicyUpdating"
        class="px-4 py-2 rounded-xl text-xs font-mono font-bold transition flex items-center gap-2 shrink-0 cursor-pointer disabled:opacity-50"
        :class="requireQrOnboarding ? 'bg-rose-500/15 text-rose-400 border border-rose-500/30 hover:bg-rose-500/25' : 'bg-purple-600 text-white hover:bg-purple-500 shadow-xs'"
      >
        <span>{{ requireQrOnboarding ? 'Disable QR Enforcement' : 'Enable QR Enforcement' }}</span>
      </button>
    </div>

    <!-- QR Station Content Grid -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
      <!-- Col 1: Config & Countdown (col-span-7) -->
      <div class="lg:col-span-7 space-y-4 p-5 rounded-2xl border" :class="darkMode ? 'bg-[#0a0e17] border-white/10' : 'bg-slate-50 border-slate-200/80'">
        <!-- Custom Base URL Config -->
        <div>
          <label class="text-[11px] font-mono font-bold block mb-1.5" :class="darkMode ? 'text-slate-300' : 'text-slate-700'" for="deskqrkiosksection-f1">
            Station Kiosk Base URL (Host / LAN IP)
          </label>
          <div class="flex items-center gap-2">
            <input id="deskqrkiosksection-f1"
              v-model="customBaseUrl"
              @change="fetchOnboardingQr"
              type="text"
              :placeholder="qrData?.lan_ip ? `http://${qrData.lan_ip}:3000` : 'e.g. https://washqueue.campus.edu'"
              class="flex-1 px-3.5 py-2 rounded-xl border text-xs font-mono focus:outline-none focus:border-sky-500 transition"
              :class="darkMode ? 'bg-[#121824] border-white/10 text-white placeholder-zinc-600' : 'bg-white border-slate-300 text-slate-900 placeholder-slate-400'"
            />
            <button
              @click="fetchOnboardingQr"
              class="px-3.5 py-2 rounded-xl border font-mono font-bold text-xs transition active:scale-95 shrink-0 cursor-pointer"
              :class="darkMode ? 'bg-slate-800 border-slate-700 text-slate-300 hover:text-white' : 'bg-white border-slate-300 text-slate-700 hover:bg-slate-100'"
            >
              Update
            </button>
          </div>
          <p class="text-[10px] font-mono text-slate-400 dark:text-slate-500 mt-1">
            Ensure this URL is reachable from student smartphones connected to campus Wi-Fi or mobile data.
          </p>
        </div>

        <!-- Live Rotation Ticker -->
        <div class="p-3.5 rounded-xl border space-y-2" :class="darkMode ? 'bg-[#121824] border-white/5' : 'bg-white border-slate-200'">
          <div class="flex items-center justify-between text-xs font-mono">
            <span :class="darkMode ? 'text-slate-400' : 'text-slate-500'">Cryptographic Token Rotation:</span>
            <span class="text-amber-500 font-bold tabular-nums">{{ qrSecondsRemaining }}s until refresh</span>
          </div>
          <div class="w-full bg-slate-200 dark:bg-slate-800 h-1.5 rounded-full overflow-hidden">
            <div
              class="bg-gradient-to-r from-sky-500 via-amber-500 to-rose-500 h-full rounded-full transition-all duration-1000 ease-linear"
              :style="{ width: `${(qrSecondsRemaining / 60) * 100}%` }"
            />
          </div>
          <div class="flex items-center justify-between text-[10px] font-mono text-slate-400 dark:text-slate-500">
            <span>Rotation: 60 Seconds</span>
            <span>Student Grace Window: 5 Minutes</span>
          </div>
        </div>

        <!-- Action Buttons -->
        <div class="flex items-center gap-2 pt-1">
          <button
            @click="fetchOnboardingQr"
            :disabled="qrLoading"
            class="px-3 py-1.5 rounded-xl border text-xs font-mono font-bold transition flex items-center gap-1.5 active:scale-95 cursor-pointer disabled:opacity-50"
            :class="darkMode ? 'bg-slate-800 border-slate-700 text-slate-300 hover:text-white' : 'bg-white border-slate-300 text-slate-700 hover:bg-slate-100'"
          >
            <RefreshCw class="w-3.5 h-3.5" :class="{ 'animate-spin': qrLoading }" />
            <span>Rotate Token Now</span>
          </button>

          <button
            @click="copyQrUrl"
            class="px-3 py-1.5 rounded-xl border text-xs font-mono font-bold transition flex items-center gap-1.5 active:scale-95 cursor-pointer"
            :class="qrCopied ? 'bg-emerald-500 text-white border-emerald-600' : (darkMode ? 'bg-slate-800 border-slate-700 text-slate-300 hover:text-white' : 'bg-white border-slate-300 text-slate-700 hover:bg-slate-100')"
          >
            <Check v-if="qrCopied" class="w-3.5 h-3.5" />
            <Copy v-else class="w-3.5 h-3.5" />
            <span>{{ qrCopied ? 'Copied Link!' : 'Copy Active Link' }}</span>
          </button>
        </div>
      </div>

      <!-- Col 2: Live QR Preview Box (col-span-5) -->
      <div class="lg:col-span-5 p-5 rounded-2xl border flex flex-col items-center justify-center text-center" :class="darkMode ? 'bg-[#0a0e17] border-white/10' : 'bg-slate-50 border-slate-200/80'">
        <div 
          v-if="qrSvgPreview"
          v-html="qrSvgPreview" 
          class="w-44 h-44 sm:w-48 sm:h-48 flex items-center justify-center [&>svg]:w-full [&>svg]:h-full p-2 bg-white rounded-2xl border border-slate-200 shadow-sm"
        />
        <div v-else class="w-44 h-44 flex items-center justify-center">
          <RefreshCw class="w-6 h-6 animate-spin text-slate-400" />
        </div>

        <p class="text-xs font-mono font-bold text-slate-800 dark:text-slate-200 mt-3">
          {{ hostelName }}
        </p>
        <p class="text-[10px] font-mono text-slate-500 dark:text-slate-400 mt-0.5">
          Auto-rotates in <strong class="text-amber-500 font-bold">{{ qrSecondsRemaining }}s</strong>
        </p>
      </div>
    </div>

    <!-- Fullscreen Modal -->
    <AdminQrKioskModal
      :is-open="isKioskOpen"
      :qr-url="qrData?.default_url"
      :seconds-remaining="qrSecondsRemaining"
      :dark-mode="darkMode"
      @close="isKioskOpen = false"
      @refresh-now="fetchOnboardingQr"
    />
  </div>
</template>
