<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import {
  User,
  Shield,
  ArrowRight,
  Sun,
  Moon,
  CheckCircle2,
  AlertCircle,
  RefreshCw
} from 'lucide-vue-next'
import AppLogo from '~/components/common/AppLogo.vue'
import AppBranding from '~/components/common/AppBranding.vue'
import ResidentLoginForm from '~/components/auth/ResidentLoginForm.vue'
import ResidentRegisterForm from '~/components/auth/ResidentRegisterForm.vue'
import DeskQrScanNotice from '~/components/auth/DeskQrScanNotice.vue'
import RegistrationPendingNotice from '~/components/auth/RegistrationPendingNotice.vue'
import AdminPinLoginForm from '~/components/auth/AdminPinLoginForm.vue'
import SetupWizardModal from '~/components/admin/settings/SetupWizardModal.vue'

const {
  institutionName,
  hostelName,
  selectedHostelId,
  availableHostels,
  selectHostel,
  fetchAvailableHostels,
  fetchBranding
} = useHostelBranding()

const config = useRuntimeConfig()
const apiBase = config.public?.apiBaseUrl || 'http://localhost:8000'
const route = useRoute()

// Persistent Theme Synchronization
const { isDark: darkMode, setTheme } = useAppTheme()

// Mode: 'student' | 'admin'
const loginRole = ref('student')

// Student Auth State
const studentMode = ref('login') // 'login' | 'register'

// Registration Policy & QR State
const requireQrOnboarding = ref(false)
const registrationToken = ref('')
const verifiedHostel = ref('')
const isVerifyingToken = ref(false)
const isTokenValid = ref(false)
const isTokenExpired = ref(false)
const tokenError = ref('')
const remainingSeconds = ref(0)
let timerInterval = null

// First-Run Database Setup State
const isSetupRequired = ref(false)
const checkSetupStatus = async () => {
  try {
    const res = await $fetch(`${apiBase}/api/system/setup-status`)
    if (res.setup_required) {
      isSetupRequired.value = true
    }
  } catch (e) {}
}

const handleSetupComplete = async (data) => {
  isSetupRequired.value = false
  await Promise.all([
    fetchAvailableHostels(apiBase),
    fetchBranding(apiBase)
  ])
  navigateTo('/admin')
}

const fetchRegistrationPolicy = async () => {
  try {
    const res = await $fetch(`${apiBase}/api/auth/registration-policy`)
    requireQrOnboarding.value = !!res.require_qr_onboarding
  } catch (e) {
    requireQrOnboarding.value = false
  }
}

// Registration Request Approval State
const isRegistrationSubmitted = ref(false)
const registrationSubmittedData = ref(null)

// UI Feedback State
const isLoading = ref(false)
const errorMessage = ref('')
const successMessage = ref('')

const clearFeedback = () => {
  errorMessage.value = ''
  successMessage.value = ''
}

const studentRole = () => {
  loginRole.value = 'student'
  clearFeedback()
}

// Format Remaining Grace Time MM:SS
const formattedTimeRemaining = computed(() => {
  const m = Math.floor(remainingSeconds.value / 60)
  const s = remainingSeconds.value % 60
  return `${m}:${s.toString().padStart(2, '0')}`
})

const startGraceTimer = (seconds) => {
  if (timerInterval) clearInterval(timerInterval)
  remainingSeconds.value = seconds
  timerInterval = setInterval(() => {
    if (remainingSeconds.value > 0) {
      remainingSeconds.value--
    } else {
      clearInterval(timerInterval)
      isTokenExpired.value = true
      isTokenValid.value = false
      tokenError.value = 'Your registration session has expired. Please scan the current live QR code on the laundry desk.'
    }
  }, 1000)
}

// Verify incoming QR token from URL query params
const verifyTokenFromUrl = async () => {
  const token = (route.query.token || route.query.registration_token || route.query.t)?.toString()
  const mode = route.query.mode?.toString()
  const role = (route.query.role || route.query.r)?.toString()

  if (role === 'admin') {
    loginRole.value = 'admin'
  } else if (role === 'student' || role === 'resident') {
    loginRole.value = 'student'
  }

  if (mode === 'register' || token) {
    studentMode.value = 'register'
  }

  if (token) {
    registrationToken.value = token
    isVerifyingToken.value = true
    tokenError.value = ''
    try {
      const res = await $fetch(`${apiBase}/api/admin/onboarding-qr/verify`, {
        method: 'POST',
        body: { token }
      })

      if (res.status === 'valid') {
        isTokenValid.value = true
        isTokenExpired.value = false
        verifiedHostel.value = res.hostel_id || route.query.hostel?.toString() || hostelName.value
        startGraceTimer(res.remaining_seconds || 300)
      } else {
        isTokenValid.value = false
        tokenError.value = res.message || 'Scanned QR code is invalid or has expired.'
      }
    } catch (err) {
      isTokenValid.value = false
      tokenError.value = err.data?.detail || err.message || 'QR code verification failed. Please scan the live desk screen.'
    } finally {
      isVerifyingToken.value = false
    }
  }
}

onMounted(async () => {
  await Promise.all([
    checkSetupStatus(),
    fetchAvailableHostels(apiBase),
    fetchRegistrationPolicy(),
    fetchBranding(apiBase)
  ])
  verifyTokenFromUrl()
})

onUnmounted(() => {
  if (timerInterval) clearInterval(timerInterval)
})

watch(() => route.query, () => {
  verifyTokenFromUrl()
})

// Student Login Submission
const handleStudentLogin = async (credentials) => {
  clearFeedback()
  isLoading.value = true

  try {
    const payload = {
      room_number: credentials.room_number,
      password: credentials.password,
      name: credentials.name,
      hostel_id: credentials.hostel_id || selectedHostelId.value,
      hostel: hostelName.value
    }

    const res = await $fetch(`${apiBase}/api/auth/login`, {
      method: 'POST',
      body: payload
    })

    if (typeof window !== 'undefined') {
      localStorage.setItem('washqueue_student_user', JSON.stringify(res))
    }

    successMessage.value = `Welcome back, ${res.name || 'Resident'}! Redirecting to laundry hub...`
    setTimeout(() => {
      navigateTo('/resident')
    }, 700)
  } catch (err) {
    errorMessage.value = err.data?.detail || err.message || 'Authentication failed. Please check your credentials.'
  } finally {
    isLoading.value = false
  }
}

// Student Register Submission
const handleStudentRegister = async (formData) => {
  clearFeedback()
  isLoading.value = true

  try {
    if (requireQrOnboarding.value && (!isTokenValid.value || !registrationToken.value)) {
      errorMessage.value = 'A valid physical hostel QR code scan is required to register.'
      isLoading.value = false
      return
    }

    const payload = {
      name: formData.name,
      room_number: formData.room_number,
      password: formData.password,
      phone: formData.phone,
      registration_token: registrationToken.value || undefined,
      hostel_id: formData.hostel_id || selectedHostelId.value,
      hostel: hostelName.value,
      university: institutionName.value
    }

    const res = await $fetch(`${apiBase}/api/auth/register`, {
      method: 'POST',
      body: payload
    })

    if (res.status === 'pending') {
      registrationSubmittedData.value = res
      isRegistrationSubmitted.value = true
      successMessage.value = `Registration request submitted for Room ${res.room_number}! Pending administrator review.`
    } else {
      if (typeof window !== 'undefined') {
        localStorage.setItem('washqueue_student_user', JSON.stringify(res))
      }
      successMessage.value = `Welcome, ${res.name}! Account registered for ${res.hostel || hostelName.value}. Redirecting to hub...`
      setTimeout(() => {
        navigateTo('/resident')
      }, 700)
    }
  } catch (err) {
    errorMessage.value = err.data?.detail || err.message || 'Authentication failed. Please check your credentials.'
  } finally {
    isLoading.value = false
  }
}

// Reset from pending approval view back to login view
const handlePendingReturn = () => {
  studentMode.value = 'login'
  isRegistrationSubmitted.value = false
  clearFeedback()
}

// Admin PIN Verification
const handleAdminPinSubmit = async (pin) => {
  clearFeedback()
  isLoading.value = true

  if (!pin) {
    errorMessage.value = 'Please enter the Operator Security PIN.'
    isLoading.value = false
    return
  }

  try {
    const res = await $fetch(`${apiBase}/api/admin/verify-pin`, {
      method: 'POST',
      body: { pin }
    })

    if (res.valid) {
      if (typeof window !== 'undefined') {
        sessionStorage.setItem('admin_pin', pin)
      }
      successMessage.value = 'PIN verified! Opening Operator Console...'
      setTimeout(() => {
        navigateTo('/admin')
      }, 600)
    }
  } catch (err) {
    errorMessage.value = err.data?.detail || 'Invalid Admin PIN. Please try again.'
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
  <div
    :class="[
      'min-h-screen flex flex-col justify-between font-sans antialiased transition-colors duration-200',
      darkMode ? 'bg-[#0c0e14] text-slate-100' : 'bg-[#f6f8fa] text-slate-900'
    ]"
  >
    <!-- TOP NAVIGATION HEADER -->
    <header
      :class="[
        'w-full px-5 py-4 border-b flex items-center justify-between transition-colors',
        darkMode ? 'bg-[#10131a]/80 border-slate-800/80 backdrop-blur-md' : 'bg-white/80 border-slate-200/80 backdrop-blur-md'
      ]"
    >
      <NuxtLink to="/" class="flex items-center gap-2.5 group">
        <AppBranding
          :compact="true"
          :dark-mode="darkMode"
          logo-mode="icon"
        />
      </NuxtLink>

      <div class="flex items-center gap-2">
        <!-- Guest / Hub Quick Link -->
        <NuxtLink
          to="/resident"
          :class="[
            'hidden sm:flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold transition-all',
            darkMode
              ? 'text-slate-400 hover:text-white hover:bg-slate-800/80'
              : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
          ]"
        >
          <span>Continue to Laundry Hub</span>
          <ArrowRight class="w-3 h-3" />
        </NuxtLink>

        <!-- Theme Toggle -->
        <div class="flex items-center p-0.5 rounded-full bg-slate-100 dark:bg-slate-800 border border-slate-200/80 dark:border-slate-700/80">
          <button
            @click="setTheme('light')"
            :class="[
              'p-1.5 rounded-full transition-all cursor-pointer',
              !darkMode ? 'bg-white text-amber-500 shadow-xs' : 'text-slate-400 hover:text-slate-700 dark:hover:text-white'
            ]"
            title="Light Mode"
          >
            <Sun class="w-3.5 h-3.5" />
          </button>
          <button
            @click="setTheme('dark')"
            :class="[
              'p-1.5 rounded-full transition-all cursor-pointer',
              darkMode ? 'bg-slate-900 text-sky-400 shadow-xs' : 'text-slate-400 hover:text-slate-700'
            ]"
            title="Dark Mode"
          >
            <Moon class="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </header>

    <!-- MAIN LOGIN / REGISTER CARD -->
    <main class="flex-1 flex items-center justify-center p-4 sm:p-6 my-4">
      <div
        :class="[
          'w-full max-w-md rounded-[32px] border p-6 sm:p-8 transition-all shadow-xl',
          darkMode ? 'bg-[#151921] border-slate-800 shadow-black/40' : 'bg-white border-slate-200/80 shadow-[0_4px_25px_rgba(0,0,0,0.04)]'
        ]"
      >
        <!-- Card Header with Logo + Org & Hostel Identity -->
        <div class="text-center mb-6">
          <div class="flex justify-center mb-3">
            <AppLogo mode="icon" :dark-mode="darkMode" size-class="h-14 w-14" />
          </div>
          <h2 class="text-xl sm:text-2xl font-black tracking-tight text-slate-900 dark:text-white">
            WashQueue Access
          </h2>
          <div class="flex items-center justify-center gap-1.5 mt-1 text-xs font-semibold text-slate-500 dark:text-slate-400">
            <span class="font-bold text-slate-700 dark:text-slate-200">{{ institutionName }}</span>
            <span>•</span>
            <span class="text-sky-600 dark:text-sky-400 font-bold">{{ hostelName }}</span>
          </div>
          <p class="text-xs text-slate-500 dark:text-slate-400 mt-2 font-medium">
            Choose your account type to continue:
          </p>
        </div>

        <!-- ROLE SWITCHER TABS (Resident vs Admin) -->
        <div
          :class="[
            'grid grid-cols-2 p-1.5 rounded-2xl border mb-6 transition-colors',
            darkMode ? 'bg-[#10131a] border-slate-800' : 'bg-slate-100/90 border-slate-200/80'
          ]"
        >
          <button
            @click="studentRole"
            :class="[
              'py-2.5 px-3 rounded-xl text-xs font-extrabold transition-all flex items-center justify-center gap-2 cursor-pointer',
              loginRole === 'student'
                ? 'bg-white dark:bg-slate-800 text-sky-600 dark:text-sky-400 shadow-xs ring-1 ring-black/5 dark:ring-white/10'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
            ]"
          >
            <User class="w-4 h-4" />
            <span>Resident</span>
          </button>

          <button
            @click="loginRole = 'admin'; clearFeedback()"
            :class="[
              'py-2.5 px-3 rounded-xl text-xs font-extrabold transition-all flex items-center justify-center gap-2 cursor-pointer',
              loginRole === 'admin'
                ? 'bg-white dark:bg-slate-800 text-emerald-600 dark:text-emerald-400 shadow-xs ring-1 ring-black/5 dark:ring-white/10'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
            ]"
          >
            <Shield class="w-4 h-4" />
            <span>Hostel Admin</span>
          </button>
        </div>

        <!-- ALERT FEEDBACK -->
        <div
          v-if="errorMessage"
          class="mb-4 p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900/60 text-rose-700 dark:text-rose-300 text-xs flex items-center gap-2"
        >
          <AlertCircle class="w-4 h-4 shrink-0" />
          <span>{{ errorMessage }}</span>
        </div>

        <div
          v-if="successMessage"
          class="mb-4 p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-900/60 text-emerald-700 dark:text-emerald-300 text-xs flex items-center gap-2"
        >
          <CheckCircle2 class="w-4 h-4 shrink-0" />
          <span>{{ successMessage }}</span>
        </div>

        <!-- =================================================================== -->
        <!-- TAB 1: RESIDENT STUDENT AUTH                                       -->
        <!-- =================================================================== -->
        <div v-if="loginRole === 'student'" class="space-y-4">
          <!-- Sign In vs Register sub-toggle -->
          <div class="flex items-center justify-center gap-6 text-xs font-semibold pb-2 border-b border-slate-100 dark:border-slate-800">
            <button
              @click="studentMode = 'login'; clearFeedback()"
              :class="[
                'cursor-pointer transition-colors',
                studentMode === 'login'
                  ? 'text-sky-600 dark:text-sky-400 font-bold border-b-2 border-sky-600 pb-1 -mb-2.5'
                  : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
              ]"
            >
              Resident Sign In
            </button>
            <button
              @click="studentMode = 'register'; clearFeedback()"
              :class="[
                'cursor-pointer transition-colors',
                studentMode === 'register'
                  ? 'text-sky-600 dark:text-sky-400 font-bold border-b-2 border-sky-600 pb-1 -mb-2.5'
                  : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
              ]"
            >
              New Resident Sign Up
            </button>
          </div>

          <!-- SUB-VIEW A: RESIDENT LOGIN FORM -->
          <ResidentLoginForm
            v-if="studentMode === 'login'"
            :available-hostels="availableHostels"
            :selected-hostel-id="selectedHostelId"
            :is-loading="isLoading"
            :require-qr-onboarding="requireQrOnboarding"
            :dark-mode="darkMode"
            @submit-login="handleStudentLogin"
            @select-hostel="selectHostel"
            @switch-to-register="studentMode = 'register'; clearFeedback()"
            @switch-to-admin="loginRole = 'admin'; clearFeedback()"
          />

          <!-- SUB-VIEW B: REGISTRATION SUBMITTED PENDING APPROVAL -->
          <RegistrationPendingNotice
            v-else-if="studentMode === 'register' && isRegistrationSubmitted"
            :registration-data="registrationSubmittedData"
            :verified-hostel="verifiedHostel"
            :hostel-name="hostelName"
            :dark-mode="darkMode"
            @return-to-login="handlePendingReturn"
          />

          <!-- SUB-VIEW C1: VERIFICATION LOADING SPINNER -->
          <div v-else-if="studentMode === 'register' && isVerifyingToken" class="text-center py-8">
            <RefreshCw class="w-8 h-8 text-sky-500 animate-spin mx-auto mb-3" />
            <h3 class="text-sm font-bold text-slate-900 dark:text-white">Verifying Desk QR Code...</h3>
            <p class="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Validating hostel signature with security station...
            </p>
          </div>

          <!-- SUB-VIEW C2: REGISTRATION FORM (Open Sign-up or Verified QR Code) -->
          <ResidentRegisterForm
            v-else-if="studentMode === 'register' && (!requireQrOnboarding || (isTokenValid && !isTokenExpired))"
            :available-hostels="availableHostels"
            :selected-hostel-id="selectedHostelId"
            :is-loading="isLoading"
            :require-qr-onboarding="requireQrOnboarding"
            :is-token-valid="isTokenValid"
            :formatted-time-remaining="formattedTimeRemaining"
            :verified-hostel="verifiedHostel"
            :hostel-name="hostelName"
            :dark-mode="darkMode"
            @submit-register="handleStudentRegister"
            @select-hostel="selectHostel"
            @switch-to-login="studentMode = 'login'; clearFeedback()"
          />

          <!-- SUB-VIEW D: NO QR TOKEN PROVIDED / EXPIRED GUIDANCE VIEW (Shown when QR enforced) -->
          <DeskQrScanNotice
            v-else-if="studentMode === 'register' && requireQrOnboarding"
            :token-error="tokenError"
            :is-token-expired="isTokenExpired"
            :dark-mode="darkMode"
            @switch-to-login="studentMode = 'login'; clearFeedback()"
          />
        </div>

        <!-- =================================================================== -->
        <!-- TAB 2: HOSTEL OPERATOR / ADMIN PIN LOGIN                           -->
        <!-- =================================================================== -->
        <AdminPinLoginForm
          v-else
          :is-loading="isLoading"
          :dark-mode="darkMode"
          @submit-admin="handleAdminPinSubmit"
          @switch-to-resident="studentRole"
        />
      </div>
    </main>

    <!-- FOOTER -->
    <footer
      :class="[
        'w-full py-4 px-6 border-t text-center text-xs transition-colors',
        darkMode ? 'border-slate-800/80 text-slate-500' : 'border-slate-200/80 text-slate-500'
      ]"
    >
      <div class="max-w-md mx-auto flex items-center justify-between">
        <span>WashQueue Smart Laundry System</span>
        <div class="flex items-center gap-3">
          <NuxtLink to="/" class="font-medium text-slate-500 hover:text-slate-800 dark:hover:text-slate-200 hover:underline">
            Campus Home
          </NuxtLink>
          <span class="text-slate-300 dark:text-slate-700">•</span>
          <NuxtLink to="/resident" class="font-semibold text-sky-600 dark:text-sky-400 hover:underline">
            Laundry Hub →
          </NuxtLink>
        </div>
      </div>
    </footer>

    <!-- FIRST-RUN DATABASE SETUP WIZARD -->
    <SetupWizardModal
      :is-open="isSetupRequired"
      :dark-mode="darkMode"
      :api-base="apiBase"
      @setup-complete="handleSetupComplete"
    />
  </div>
</template>
