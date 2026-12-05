<script setup>
import { ref, computed } from 'vue'
import {
  Sparkles,
  School,
  Building2,
  KeyRound,
  ShieldCheck,
  Globe2,
  ArrowRight,
  Check,
  AlertCircle,
  Loader2
} from 'lucide-vue-next'

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false
  },
  darkMode: {
    type: Boolean,
    default: false
  },
  apiBase: {
    type: String,
    default: 'http://localhost:8000'
  }
})

const emit = defineEmits(['close', 'setup-complete'])

const step = ref(1) // 1: Institution & Timezone, 2: First Hostel, 3: Admin PIN
const isSubmitting = ref(false)
const errorMessage = ref('')
const successMessage = ref('')

const form = ref({
  institution_name: '',
  institution_short: '',
  timezone: 'Asia/Kolkata',
  hostel_name: '',
  hostel_code: '',
  admin_pin: '',
  confirm_pin: '',
  setup_token: ''
})

const timezoneOptions = [
  'Asia/Kolkata',
  'UTC',
  'America/New_York',
  'America/Los_Angeles',
  'Europe/London',
  'Asia/Singapore',
  'Asia/Tokyo',
  'Australia/Sydney'
]

const canProceedStep1 = computed(() => {
  return form.value.institution_name.trim().length >= 2 && form.value.timezone
})

const canProceedStep2 = computed(() => {
  return form.value.hostel_name.trim().length >= 2 && form.value.hostel_code.trim().length >= 2
})

const canSubmit = computed(() => {
  return (
    canProceedStep1.value &&
    canProceedStep2.value &&
    form.value.admin_pin.length >= 6 &&
    form.value.admin_pin === form.value.confirm_pin
  )
})

const autoFillHostelCode = () => {
  if (!form.value.hostel_code && form.value.hostel_name) {
    form.value.hostel_code = form.value.hostel_name
      .trim()
      .toUpperCase()
      .replace(/[^A-Z0-9]/g, '-')
      .replace(/-+/g, '-')
      .slice(0, 12)
  }
}

const autoFillShortName = () => {
  if (!form.value.institution_short && form.value.institution_name) {
    const parts = form.value.institution_name.trim().split(/\s+/)
    if (parts.length > 1) {
      form.value.institution_short = parts.map(p => p[0]).join('').toUpperCase().slice(0, 6)
    }
  }
}

const handleSubmitSetup = async () => {
  errorMessage.value = ''
  successMessage.value = ''

  if (form.value.admin_pin !== form.value.confirm_pin) {
    errorMessage.value = 'Admin PINs do not match.'
    return
  }

  isSubmitting.value = true

  try {
    const payload = {
      institution_name: form.value.institution_name.trim(),
      institution_short: form.value.institution_short.trim() || undefined,
      timezone: form.value.timezone,
      hostel_name: form.value.hostel_name.trim(),
      hostel_code: form.value.hostel_code.trim().toUpperCase(),
      admin_pin: form.value.admin_pin.trim()
    }

    const res = await $fetch(`${props.apiBase}/api/system/setup`, {
      method: 'POST',
      headers: form.value.setup_token ? { 'X-Setup-Token': form.value.setup_token.trim() } : {},
      body: payload
    })

    successMessage.value = 'System initialized successfully! Welcome to WashQueue.'
    
    // Save authenticated state locally
    if (typeof window !== 'undefined') {
      sessionStorage.setItem('admin_pin', form.value.admin_pin.trim())
    }

    setTimeout(() => {
      emit('setup-complete', {
        admin_pin: form.value.admin_pin.trim(),
        institution_id: res.institution_id,
        hostel_id: res.hostel_id
      })
    }, 1000)
  } catch (err) {
    errorMessage.value = err.data?.detail || err.message || 'Setup initialization failed. Please try again.'
  } finally {
    isSubmitting.value = false
  }
}
</script>

<template>
  <div
    v-if="isOpen"
    v-dialog="{ close: () => emit('close'), label: 'First-time setup' }" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm"
  >
    <div
      :class="[
        'w-full max-w-xl rounded-2xl border shadow-2xl overflow-hidden transition-all duration-300',
        darkMode ? 'bg-[#0f172a] border-slate-700/80 text-white' : 'bg-white border-slate-200 text-slate-900'
      ]"
    >
      <!-- Header Banner -->
      <div
        class="px-6 py-5 border-b"
        :class="darkMode ? 'border-slate-800 bg-slate-900/60' : 'border-slate-100 bg-gradient-to-r from-sky-50 to-indigo-50/50'"
      >
        <div class="flex items-center gap-3">
          <div class="p-2.5 rounded-xl bg-sky-500/10 text-sky-500 border border-sky-500/20">
            <Sparkles class="w-6 h-6 animate-pulse" />
          </div>
          <div>
            <h2 class="text-base font-bold tracking-tight">WashQueue Initial Setup Wizard</h2>
            <p class="text-xs text-slate-500 dark:text-slate-400">
              Database is ready. Configure your institution and first hostel to launch.
            </p>
          </div>
        </div>

        <!-- Step Indicator -->
        <div class="flex items-center gap-2 mt-4">
          <div
            v-for="s in [1, 2, 3]"
            :key="s"
            class="flex-1 h-1.5 rounded-full transition-all duration-300"
            :class="s <= step ? 'bg-sky-500' : (darkMode ? 'bg-slate-800' : 'bg-slate-200')"
          />
        </div>
      </div>

      <!-- Modal Body -->
      <div class="p-6">
        <!-- Error Alert -->
        <div
          v-if="errorMessage"
          class="mb-4 p-3 rounded-xl border bg-rose-50 dark:bg-rose-950/40 border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 text-xs flex items-center gap-2"
        >
          <AlertCircle class="w-4 h-4 shrink-0" />
          <span>{{ errorMessage }}</span>
        </div>

        <!-- Success Alert -->
        <div
          v-if="successMessage"
          class="mb-4 p-3 rounded-xl border bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-900 text-emerald-700 dark:text-emerald-300 text-xs flex items-center gap-2"
        >
          <Check class="w-4 h-4 shrink-0" />
          <span>{{ successMessage }}</span>
        </div>

        <!-- Step 1: Institution & Timezone -->
        <div v-if="step === 1" class="space-y-4">
          <div class="flex items-center gap-2 text-xs font-semibold text-sky-500 uppercase tracking-wider">
            <School class="w-4 h-4" />
            <span>Step 1: Campus & Institution</span>
          </div>

          <div>
            <label class="block text-xs font-bold mb-1 text-slate-700 dark:text-slate-300" for="setupwizardmodal-f1">
              Institution / University Name <span class="text-rose-500">*</span>
            </label>
            <input id="setupwizardmodal-f1"
              v-model="form.institution_name"
              @blur="autoFillShortName"
              type="text"
              required
              placeholder="e.g. Apex Institute of Technology"
              class="w-full px-3.5 py-2.5 rounded-xl border text-xs font-medium focus:outline-none focus:ring-2 focus:ring-sky-500/20"
              :class="darkMode ? 'bg-slate-900 border-slate-700 text-white focus:border-sky-500' : 'bg-slate-50 border-slate-200 text-slate-900 focus:border-sky-500'"
            />
          </div>

          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-bold mb-1 text-slate-700 dark:text-slate-300" for="setupwizardmodal-f2">
                Short Name / Code
              </label>
              <input id="setupwizardmodal-f2"
                v-model="form.institution_short"
                type="text"
                placeholder="e.g. AIT"
                class="w-full px-3.5 py-2.5 rounded-xl border text-xs font-medium uppercase focus:outline-none focus:ring-2 focus:ring-sky-500/20"
                :class="darkMode ? 'bg-slate-900 border-slate-700 text-white focus:border-sky-500' : 'bg-slate-50 border-slate-200 text-slate-900 focus:border-sky-500'"
              />
            </div>

            <div>
              <label class="block text-xs font-bold mb-1 text-slate-700 dark:text-slate-300" for="setupwizardmodal-f3">
                Timezone
              </label>
              <select id="setupwizardmodal-f3"
                v-model="form.timezone"
                class="w-full px-3.5 py-2.5 rounded-xl border text-xs font-medium focus:outline-none focus:ring-2 focus:ring-sky-500/20"
                :class="darkMode ? 'bg-slate-900 border-slate-700 text-white focus:border-sky-500' : 'bg-slate-50 border-slate-200 text-slate-900 focus:border-sky-500'"
              >
                <option v-for="tz in timezoneOptions" :key="tz" :value="tz">
                  {{ tz }}
                </option>
              </select>
            </div>
          </div>
        </div>

        <!-- Step 2: First Hostel -->
        <div v-else-if="step === 2" class="space-y-4">
          <div class="flex items-center gap-2 text-xs font-semibold text-sky-500 uppercase tracking-wider">
            <Building2 class="w-4 h-4" />
            <span>Step 2: First Residence Hostel</span>
          </div>

          <div>
            <label class="block text-xs font-bold mb-1 text-slate-700 dark:text-slate-300" for="setupwizardmodal-f4">
              Hostel / Residence Hall Name <span class="text-rose-500">*</span>
            </label>
            <input id="setupwizardmodal-f4"
              v-model="form.hostel_name"
              @blur="autoFillHostelCode"
              type="text"
              required
              placeholder="e.g. Block B • Aryabhatta Hall"
              class="w-full px-3.5 py-2.5 rounded-xl border text-xs font-medium focus:outline-none focus:ring-2 focus:ring-sky-500/20"
              :class="darkMode ? 'bg-slate-900 border-slate-700 text-white focus:border-sky-500' : 'bg-slate-50 border-slate-200 text-slate-900 focus:border-sky-500'"
            />
          </div>

          <div>
            <label class="block text-xs font-bold mb-1 text-slate-700 dark:text-slate-300" for="setupwizardmodal-f5">
              Hostel Code / Identifier <span class="text-rose-500">*</span>
            </label>
            <input id="setupwizardmodal-f5"
              v-model="form.hostel_code"
              type="text"
              required
              placeholder="e.g. BLOCK-B"
              class="w-full px-3.5 py-2.5 rounded-xl border text-xs font-medium uppercase focus:outline-none focus:ring-2 focus:ring-sky-500/20"
              :class="darkMode ? 'bg-slate-900 border-slate-700 text-white focus:border-sky-500' : 'bg-slate-50 border-slate-200 text-slate-900 focus:border-sky-500'"
            />
            <p class="text-[11px] text-slate-400 mt-1">Used for student URL routing and Edge Bridge synchronization.</p>
          </div>
        </div>

        <!-- Step 3: Admin PIN -->
        <div v-else class="space-y-4">
          <div class="flex items-center gap-2 text-xs font-semibold text-sky-500 uppercase tracking-wider">
            <ShieldCheck class="w-4 h-4" />
            <span>Step 3: Security & Admin PIN</span>
          </div>

          <div>
            <label class="block text-xs font-bold mb-1 text-slate-700 dark:text-slate-300" for="setupwizardmodal-f6">
              Create Admin Access PIN <span class="text-rose-500">*</span>
            </label>
            <input id="setupwizardmodal-f6"
              v-model="form.admin_pin"
              type="password"
              maxlength="64"
              required
              placeholder="At least 6 characters"
              class="w-full px-3.5 py-2.5 rounded-xl border text-xs font-mono font-bold tracking-widest focus:outline-none focus:ring-2 focus:ring-sky-500/20"
              :class="darkMode ? 'bg-slate-900 border-slate-700 text-white focus:border-sky-500' : 'bg-slate-50 border-slate-200 text-slate-900 focus:border-sky-500'"
            />
          </div>

          <div>
            <label class="block text-xs font-bold mb-1 text-slate-700 dark:text-slate-300" for="setupwizardmodal-f7">
              Setup Token <span class="text-slate-400">(only if the server has SETUP_TOKEN set)</span>
            </label>
            <input id="setupwizardmodal-f7"
              v-model="form.setup_token"
              type="password"
              class="w-full px-3.5 py-2.5 rounded-xl border text-xs font-mono focus:outline-none focus:ring-2 focus:ring-sky-500/20"
              :class="darkMode ? 'bg-slate-900 border-slate-700 text-white focus:border-sky-500' : 'bg-slate-50 border-slate-200 text-slate-900 focus:border-sky-500'"
            />
          </div>

          <div>
            <label class="block text-xs font-bold mb-1 text-slate-700 dark:text-slate-300" for="setupwizardmodal-f8">
              Confirm Admin PIN <span class="text-rose-500">*</span>
            </label>
            <input id="setupwizardmodal-f8"
              v-model="form.confirm_pin"
              type="password"
              maxlength="64"
              required
              placeholder="Re-enter Admin PIN"
              class="w-full px-3.5 py-2.5 rounded-xl border text-xs font-mono font-bold tracking-widest focus:outline-none focus:ring-2 focus:ring-sky-500/20"
              :class="darkMode ? 'bg-slate-900 border-slate-700 text-white focus:border-sky-500' : 'bg-slate-50 border-slate-200 text-slate-900 focus:border-sky-500'"
            />
          </div>
        </div>
      </div>

      <!-- Modal Footer -->
      <div
        class="px-6 py-4 border-t flex items-center justify-between"
        :class="darkMode ? 'border-slate-800 bg-slate-900/40' : 'border-slate-100 bg-slate-50/50'"
      >
        <button
          v-if="step > 1"
          @click="step--"
          type="button"
          class="px-4 py-2 rounded-xl text-xs font-bold transition hover:bg-slate-200 dark:hover:bg-slate-800"
          :disabled="isSubmitting"
        >
          Back
        </button>
        <div v-else />

        <div>
          <button
            v-if="step < 3"
            @click="step++"
            :disabled="(step === 1 && !canProceedStep1) || (step === 2 && !canProceedStep2)"
            type="button"
            class="px-5 py-2 rounded-xl text-xs font-bold bg-sky-500 hover:bg-sky-600 text-white transition disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-1.5 shadow-sm"
          >
            <span>Continue</span>
            <ArrowRight class="w-3.5 h-3.5" />
          </button>

          <button
            v-else
            @click="handleSubmitSetup"
            :disabled="!canSubmit || isSubmitting"
            type="button"
            class="px-5 py-2 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-700 text-white transition disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-1.5 shadow-sm"
          >
            <Loader2 v-if="isSubmitting" class="w-3.5 h-3.5 animate-spin" />
            <Check v-else class="w-3.5 h-3.5" />
            <span>{{ isSubmitting ? 'Initializing...' : 'Complete & Launch' }}</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

