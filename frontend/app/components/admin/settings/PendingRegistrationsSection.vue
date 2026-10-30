<script setup>
import { ref, onMounted } from 'vue'
import {
  Clock,
  RefreshCw,
  Check,
  X,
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
  },
  hostelName: {
    type: String,
    default: ''
  }
})

const emit = defineEmits(['user-approved', 'user-rejected', 'refresh-needed'])

const { formatDateTime } = useAppTimezone()

const pendingUsers = ref([])
const pendingLoading = ref(false)
const actionInProgressId = ref(null)

const fetchPendingUsers = async () => {
  if (!props.adminPin) return
  pendingLoading.value = true
  try {
    const config = useRuntimeConfig()
    const apiBase = config.public?.apiBaseUrl || 'http://localhost:8000'
    const data = await $fetch(`${apiBase}/api/admin/registration-requests`, {
      headers: { 'X-Admin-PIN': props.adminPin }
    })
    pendingUsers.value = data || []
  } catch (err) {
    console.error('Failed to fetch pending registration requests:', err)
  } finally {
    pendingLoading.value = false
  }
}

const approveUser = async (user) => {
  if (!props.adminPin || actionInProgressId.value) return
  actionInProgressId.value = user.id
  try {
    const config = useRuntimeConfig()
    const apiBase = config.public?.apiBaseUrl || 'http://localhost:8000'
    await $fetch(`${apiBase}/api/admin/registration-requests/${user.id}/approve`, {
      method: 'POST',
      headers: { 'X-Admin-PIN': props.adminPin },
      body: {}
    })
    await fetchPendingUsers()
    emit('user-approved', user)
    emit('refresh-needed')
  } catch (err) {
    console.error('Failed to approve registration:', err)
    alert(err.data?.detail || 'Failed to approve registration.')
  } finally {
    actionInProgressId.value = null
  }
}

const rejectUser = async (user) => {
  if (!props.adminPin || actionInProgressId.value) return
  const reason = prompt(`Optional: Enter rejection reason for Room ${user.room_number} (${user.name}):`, 'Room mismatch or duplicate registration')
  if (reason === null) return

  actionInProgressId.value = user.id
  try {
    const config = useRuntimeConfig()
    const apiBase = config.public?.apiBaseUrl || 'http://localhost:8000'
    await $fetch(`${apiBase}/api/admin/registration-requests/${user.id}/reject`, {
      method: 'POST',
      headers: { 'X-Admin-PIN': props.adminPin },
      body: { reason }
    })
    await fetchPendingUsers()
    emit('user-rejected', user)
    emit('refresh-needed')
  } catch (err) {
    console.error('Failed to reject registration:', err)
    alert(err.data?.detail || 'Failed to reject registration.')
  } finally {
    actionInProgressId.value = null
  }
}

onMounted(() => {
  fetchPendingUsers()
})

defineExpose({
  fetchPendingUsers
})
</script>

<template>
  <div
    class="rounded-3xl p-5 border space-y-4 transition-all"
    :class="[
      pendingUsers.length > 0
        ? (darkMode ? 'bg-amber-950/20 border-amber-500/40 shadow-lg shadow-amber-950/20' : 'bg-amber-50/70 border-amber-300 shadow-sm')
        : (darkMode ? 'bg-[#121824] border-white/10' : 'bg-white border-slate-200 shadow-xs')
    ]"
  >
    <!-- Header -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b pb-3" :class="darkMode ? 'border-white/10' : 'border-slate-100'">
      <div class="flex items-center gap-2.5">
        <div
          class="w-9 h-9 rounded-xl flex items-center justify-center text-xs font-bold transition-colors"
          :class="pendingUsers.length > 0 ? 'bg-amber-500 text-white shadow-xs' : (darkMode ? 'bg-slate-800 text-slate-400' : 'bg-slate-100 text-slate-500')"
        >
          <Clock class="w-4 h-4" :class="{ 'animate-pulse': pendingUsers.length > 0 }" />
        </div>
        <div>
          <div class="flex items-center gap-2">
            <h3 class="text-sm font-mono font-bold" :class="darkMode ? 'text-white' : 'text-slate-900'">
              PENDING_REGISTRATION_REQUESTS
            </h3>
            <span
              class="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold"
              :class="pendingUsers.length > 0 ? 'bg-amber-500 text-white animate-pulse' : (darkMode ? 'bg-slate-800 text-slate-400' : 'bg-slate-100 text-slate-500')"
            >
              {{ pendingUsers.length }} Awaiting Approval
            </span>
          </div>
          <p class="text-[11px] font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
            New hostel residents who registered and are awaiting operator authorization.
          </p>
        </div>
      </div>

      <button
        @click="fetchPendingUsers"
        :disabled="pendingLoading"
        class="px-3 py-1.5 border font-mono font-bold text-xs rounded-xl transition flex items-center gap-1.5 active:scale-95 cursor-pointer shrink-0 self-start sm:self-auto disabled:opacity-50"
        :class="darkMode ? 'bg-slate-800 border-slate-700 text-slate-300 hover:text-white' : 'bg-white border-slate-300 text-slate-700 hover:bg-slate-100'"
      >
        <RefreshCw class="w-3 h-3" :class="{ 'animate-spin': pendingLoading }" />
        <span>Refresh Requests</span>
      </button>
    </div>

    <!-- Pending List Content -->
    <div v-if="pendingUsers.length === 0" class="py-5 text-center text-xs font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
      <p class="font-medium">No pending registration requests at this time.</p>
      <p class="text-[10px] text-slate-500 dark:text-slate-600 mt-1">When students sign up for your hostel, their room requests appear here for approval.</p>
    </div>

    <div v-else class="grid grid-cols-1 md:grid-cols-2 gap-3.5">
      <div
        v-for="user in pendingUsers"
        :key="user.id"
        class="p-4 rounded-2xl border transition-all flex flex-col justify-between gap-3"
        :class="darkMode ? 'bg-[#0c1017] border-amber-500/30' : 'bg-white border-amber-200 shadow-xs'"
      >
        <div class="flex items-start justify-between gap-2">
          <div>
            <div class="flex items-center gap-2">
              <span class="font-bold text-sm" :class="darkMode ? 'text-white' : 'text-slate-900'">{{ user.name }}</span>
              <span class="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-sky-500/15 text-sky-500 border border-sky-500/30">
                Room {{ user.room_number }}
              </span>
            </div>
            <div class="text-[11px] font-mono text-slate-500 dark:text-slate-400 mt-1.5 space-y-0.5">
              <p v-if="user.phone" class="flex items-center gap-1.5">
                <span>📱 Mobile:</span>
                <strong class="text-slate-700 dark:text-slate-200">{{ user.phone }}</strong>
              </p>
              <p class="flex items-center gap-1.5">
                <span>🏢 Hall:</span>
                <span>{{ user.hostel || hostelName }}</span>
              </p>
              <p class="text-[10px] text-slate-400">
                Requested: {{ formatDateTime(user.created_at) }}
              </p>
            </div>
          </div>

          <span class="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-amber-500/20 text-amber-500 border border-amber-500/30 shrink-0">
            Pending
          </span>
        </div>

        <!-- Action Buttons -->
        <div class="flex items-center justify-end gap-2 pt-2 border-t" :class="darkMode ? 'border-white/5' : 'border-slate-100'">
          <button
            @click="rejectUser(user)"
            :disabled="actionInProgressId === user.id"
            class="px-3 py-1.5 rounded-xl border text-xs font-mono font-bold transition flex items-center gap-1.5 text-rose-500 hover:bg-rose-500/10 cursor-pointer disabled:opacity-50"
            :class="darkMode ? 'border-rose-500/30' : 'border-rose-200'"
          >
            ✕ Reject
          </button>
          <button
            @click="approveUser(user)"
            :disabled="actionInProgressId === user.id"
            class="px-3.5 py-1.5 rounded-xl text-xs font-mono font-bold transition flex items-center gap-1.5 bg-emerald-600 hover:bg-emerald-500 text-white shadow-xs cursor-pointer disabled:opacity-50"
          >
            <RefreshCw v-if="actionInProgressId === user.id" class="w-3 h-3 animate-spin" />
            <Check v-else class="w-3 h-3" />
            <span>{{ actionInProgressId === user.id ? 'Approving...' : 'Approve Resident' }}</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
