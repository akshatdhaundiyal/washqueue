<script setup>
import { ref } from 'vue'
import {
  Building2,
  ArrowRight,
  Eye,
  EyeOff,
  QrCode,
  User,
  Shield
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
  darkMode: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits([
  'submit-login',
  'select-hostel',
  'switch-to-register',
  'switch-to-admin'
])

const roomNumber = ref('')
const residentName = ref('')
const password = ref('')
const showPassword = ref(false)

const handleSubmit = () => {
  emit('submit-login', {
    room_number: roomNumber.value.trim().toUpperCase(),
    name: residentName.value.trim() || undefined,
    password: password.value,
    hostel_id: props.selectedHostelId
  })
}
</script>

<template>
  <div>
    <form @submit.prevent="handleSubmit" class="space-y-3.5 pt-1">
      <!-- Hostel Block Selector -->
      <div>
        <label class="text-[11px] font-bold text-slate-500 dark:text-slate-400 block mb-1" for="residentloginform-f1">
          Hostel / Residence Block
        </label>
        <div class="relative">
          <select id="residentloginform-f1"
            :value="selectedHostelId"
            @change="emit('select-hostel', $event.target.value)"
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

      <!-- Room Number -->
      <div>
        <label class="text-[11px] font-bold text-slate-500 dark:text-slate-400 block mb-1" for="residentloginform-f2">
          Room Number
        </label>
        <input id="residentloginform-f2"
          v-model="roomNumber"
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

      <!-- Full Name (Optional for double-sharing rooms) -->
      <div>
        <label class="text-[11px] font-bold text-slate-500 dark:text-slate-400 block mb-1" for="residentloginform-f3">
          Resident Name <span class="font-normal text-slate-400">(Optional for single rooms)</span>
        </label>
        <input id="residentloginform-f3"
          v-model="residentName"
          type="text"
          placeholder="e.g. Akshat Dhaundiyal"
          :class="[
            'w-full px-3.5 py-2.5 rounded-xl border text-xs font-medium transition focus:outline-none focus:ring-2 focus:ring-sky-500/20',
            darkMode
              ? 'bg-[#0c0e14] border-slate-700/80 text-white placeholder-slate-600 focus:border-sky-500'
              : 'bg-slate-50/80 border-slate-200 text-slate-900 placeholder-slate-400 focus:border-sky-500'
          ]"
        />
      </div>

      <!-- Password -->
      <div>
        <div class="flex items-center justify-between mb-1">
          <label class="text-[11px] font-bold text-slate-500 dark:text-slate-400 block" for="residentloginform-f4">
            Password
          </label>
        </div>
        <div class="relative">
          <input id="residentloginform-f4"
            v-model="password"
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
        class="w-full mt-2 py-3 rounded-xl text-xs font-bold transition-all bg-slate-900 text-white dark:bg-white dark:text-slate-900 shadow-md hover:opacity-90 disabled:opacity-50 flex items-center justify-center gap-2 cursor-pointer"
      >
        <span>{{ isLoading ? 'Authenticating...' : 'Sign In as Resident' }}</span>
        <ArrowRight class="w-3.5 h-3.5" />
      </button>
    </form>

    <!-- Bottom Affordances -->
    <div class="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 text-center space-y-2">
      <p class="text-[11px] text-slate-500 dark:text-slate-400">
        New resident without an account?
        <button
          type="button"
          @click="emit('switch-to-register')"
          class="text-sky-600 dark:text-sky-400 font-bold hover:underline ml-1 inline-flex items-center gap-1 cursor-pointer"
        >
          <QrCode v-if="requireQrOnboarding" class="w-3 h-3" />
          <User v-else class="w-3 h-3" />
          <span>{{ requireQrOnboarding ? 'Scan Desk QR to Register' : 'Create Resident Account' }}</span>
        </button>
      </p>

      <div>
        <button
          type="button"
          @click="emit('switch-to-admin')"
          class="text-[11px] text-slate-400 hover:text-emerald-600 dark:hover:text-emerald-400 font-semibold transition inline-flex items-center gap-1 cursor-pointer"
        >
          <Shield class="w-3 h-3 text-emerald-500" />
          <span>Hostel Staff / Operator Login →</span>
        </button>
      </div>
    </div>
  </div>
</template>
