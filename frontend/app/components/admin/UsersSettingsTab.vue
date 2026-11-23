<script setup>
import {
  RefreshCw
} from 'lucide-vue-next'
import InstitutionBrandingSection from '~/components/admin/settings/InstitutionBrandingSection.vue'
import HostelManagementSection from '~/components/admin/settings/HostelManagementSection.vue'
import TimezoneSettingsSection from '~/components/admin/settings/TimezoneSettingsSection.vue'
import DeskQrKioskSection from '~/components/admin/settings/DeskQrKioskSection.vue'
import PendingRegistrationsSection from '~/components/admin/settings/PendingRegistrationsSection.vue'
import ResidentDirectorySection from '~/components/admin/settings/ResidentDirectorySection.vue'
import SystemDiagnosticsSection from '~/components/admin/settings/SystemDiagnosticsSection.vue'

const props = defineProps({
  users: {
    type: Array,
    default: () => []
  },
  usersLoading: {
    type: Boolean,
    default: false
  },
  isWsConnected: {
    type: Boolean,
    default: false
  },
  darkMode: {
    type: Boolean,
    default: false
  },
  adminPin: {
    type: String,
    default: ''
  }
})

const emit = defineEmits(['refresh-users', 'lock-session'])

const { hostelName } = useHostelBranding()
</script>

<template>
  <section class="space-y-6 animate-fadeIn">
    <!-- Top Header -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div>
        <h2 class="text-lg font-mono font-bold" :class="darkMode ? 'text-white' : 'text-slate-900'">
          USER_DIRECTORY // SYSTEM_SETTINGS
        </h2>
        <p class="text-xs font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
          Hostel resident registry, physical desk QR station, branding, timezone diagnostics, and session security.
        </p>
      </div>

      <button 
        @click="emit('refresh-users')"
        class="px-4 py-2 border font-mono font-bold text-xs rounded-xl transition flex items-center gap-2 active:scale-95 cursor-pointer"
        :class="darkMode ? 'bg-[#121824] border-slate-800 text-slate-400 hover:text-white' : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50 shadow-xs'"
      >
        <RefreshCw class="w-3.5 h-3.5" :class="{ 'animate-spin': usersLoading }" />
        <span>Refresh User Directory</span>
      </button>
    </div>

    <!-- 1. Institution & Hostel Branding -->
    <InstitutionBrandingSection
      :admin-pin="adminPin"
      :dark-mode="darkMode"
    />

    <!-- 2. Hostel Hall Registry & Edge Gateways -->
    <HostelManagementSection
      :admin-pin="adminPin"
      :dark-mode="darkMode"
      @saved="emit('refresh-users')"
    />

    <!-- 3. Timezone & Regional Clock Settings -->
    <TimezoneSettingsSection
      :admin-pin="adminPin"
      :dark-mode="darkMode"
    />

    <!-- 4. Resident Onboarding QR Station & Kiosk -->
    <DeskQrKioskSection
      :admin-pin="adminPin"
      :dark-mode="darkMode"
      :hostel-name="hostelName"
    />

    <!-- 5. Pending Registration Requests -->
    <PendingRegistrationsSection
      :admin-pin="adminPin"
      :dark-mode="darkMode"
      :hostel-name="hostelName"
      @refresh-needed="emit('refresh-users')"
    />

    <!-- 6. Registered Resident Accounts Directory Table -->
    <ResidentDirectorySection
      :admin-pin="adminPin"
      :users="users"
      :users-loading="usersLoading"
      :dark-mode="darkMode"
      @refresh-users="emit('refresh-users')"
    />

    <!-- 7. System & Network Diagnostics Grid -->
    <SystemDiagnosticsSection
      :is-ws-connected="isWsConnected"
      :dark-mode="darkMode"
      @lock-session="emit('lock-session')"
    />
  </section>
</template>
