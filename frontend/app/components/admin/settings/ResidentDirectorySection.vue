<script setup>
import CommonConfirmDialog from '~/components/common/ConfirmDialog.vue'
import { ref, computed } from 'vue'
import {
  Search,
  RefreshCw
} from 'lucide-vue-next'

const props = defineProps({
  adminPin: {
    type: String,
    default: ''
  },
  users: {
    type: Array,
    default: () => []
  },
  usersLoading: {
    type: Boolean,
    default: false
  },
  darkMode: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['refresh-users'])

const userSearchQuery = ref('')

const resetTarget = ref(null)
const resetError = ref('')
const resetDone = ref('')
const resetBusy = ref(false)

const resetPassword = (user) => {
  resetError.value = ''
  resetDone.value = ''
  resetTarget.value = user
}

const confirmReset = async (newPassword) => {
  const user = resetTarget.value
  if (!user) return
  if ((newPassword || '').length < 6) {
    resetError.value = 'Use at least 6 characters.'
    return
  }
  resetBusy.value = true
  try {
    const config = useRuntimeConfig()
    const apiBase = config.public?.apiBaseUrl || 'http://localhost:8000'
    await $fetch(`${apiBase}/api/admin/users/${user.id}/reset-password`, {
      method: 'POST',
      headers: { 'X-Admin-PIN': props.adminPin },
      body: { new_password: newPassword }
    })
    resetDone.value = `Password reset for ${user.name}. Tell them the new password in person.`
    resetTarget.value = null
  } catch (err) {
    resetError.value = err?.data?.detail || 'Could not reset the password. Try again.'
  } finally {
    resetBusy.value = false
  }
}

const filteredUsers = computed(() => {
  if (!userSearchQuery.value.trim()) return props.users
  const q = userSearchQuery.value.toLowerCase().trim()
  return props.users.filter(u => {
    return (
      (u.name && u.name.toLowerCase().includes(q)) ||
      (u.room_number && u.room_number.toLowerCase().includes(q)) ||
      (u.email && u.email.toLowerCase().includes(q)) ||
      (u.role && u.role.toLowerCase().includes(q)) ||
      (u.hostel && u.hostel.toLowerCase().includes(q)) ||
      (u.university && u.university.toLowerCase().includes(q)) ||
      (u.college && u.college.toLowerCase().includes(q))
    )
  })
})
</script>

<template>
  <div
    class="rounded-3xl p-5 border space-y-4"
    :class="darkMode ? 'bg-[#121824] border-white/10' : 'bg-white border-slate-200 shadow-xs'"
  >
    <!-- Header -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b pb-3" :class="darkMode ? 'border-white/10' : 'border-slate-100'">
      <div>
        <span class="text-sm font-mono font-bold" :class="darkMode ? 'text-white' : 'text-slate-900'">
          Registered Resident Accounts ({{ users.length }})
        </span>
        <p class="text-xs font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">Auto-synced from SQLite / PostgreSQL</p>
      </div>

      <!-- Real-time Search Input -->
      <div class="relative w-full sm:w-80">
        <Search class="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2" :class="darkMode ? 'text-slate-400' : 'text-slate-600'" />
        <input
          v-model="userSearchQuery"
          type="text"
          placeholder="Search name, room (e.g. B-214)..."
          class="w-full pl-10 pr-9 py-2 rounded-xl border text-xs font-mono focus:outline-none focus:border-[#10b981] transition"
          :class="darkMode ? 'bg-[#0a0e17] border-white/10 text-white placeholder-zinc-600' : 'bg-slate-50 border-slate-300 text-slate-900 placeholder-slate-400'"
        />
        <button
          v-if="userSearchQuery"
          @click="userSearchQuery = ''"
          class="absolute right-3 top-1/2 -translate-y-1/2 text-xs font-mono text-slate-600 hover:text-slate-600 dark:hover:text-white cursor-pointer"
        >
          ✕
        </button>
      </div>
    </div>

    <div class="flex items-center justify-between text-xs font-mono px-1" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
      <span>Showing {{ filteredUsers.length }} of {{ users.length }} registered residents</span>
      <span v-if="userSearchQuery" class="text-emerald-500 font-bold">Filtered active</span>
    </div>

    <!-- Table -->
    <div class="overflow-x-auto rounded-2xl border" :class="darkMode ? 'border-white/10 bg-[#0a0e17]' : 'border-slate-200 bg-slate-50'">
      <table class="w-full text-left font-mono text-xs">
        <thead class="uppercase text-xs border-b" :class="darkMode ? 'bg-[#121824] text-slate-400 border-white/10' : 'bg-slate-100 text-slate-600 border-slate-200'">
          <tr>
            <th class="px-4 py-3">Resident Name</th>
            <th class="px-4 py-3">Campus & Hostel</th>
            <th class="px-4 py-3">Hostel Room</th>
            <th class="px-4 py-3">Email Address</th>
            <th class="px-4 py-3">Status</th>
            <th class="px-4 py-3">System Role</th>
            <th class="px-4 py-3">Password</th>
            <th class="px-4 py-3 text-right">User ID</th>
          </tr>
        </thead>
        <tbody class="divide-y" :class="darkMode ? 'divide-white/5 text-zinc-300' : 'divide-slate-200 text-slate-700'">
          <tr v-for="user in filteredUsers" :key="user.id" class="hover:bg-white/[0.02] transition">
            <td class="px-4 py-3 font-bold" :class="darkMode ? 'text-white' : 'text-slate-900'">
              {{ user.name }}
            </td>
            <td class="px-4 py-3">
              <div class="space-y-0.5">
                <div class="font-bold text-xs" :class="darkMode ? 'text-slate-200' : 'text-slate-800'">
                  {{ user.hostel || '—' }}
                </div>
                <div class="text-xs text-slate-400 truncate max-w-[200px]" :title="user.university || '—'">
                  {{ user.university || '—' }}
                </div>
              </div>
            </td>
            <td class="px-4 py-3 text-sky-500 font-bold">
              <div class="flex items-center gap-1.5">
                <span>{{ user.room_number ? `Room ${user.room_number}` : '—' }}</span>
                <span 
                  v-if="users.filter(u => u.room_number && u.room_number === user.room_number).length > 1"
                  class="text-xs font-mono px-1.5 py-0.2 rounded bg-indigo-500/20 text-indigo-400 border border-indigo-500/30"
                  title="Double / Shared Room"
                >
                  Shared
                </span>
              </div>
            </td>
            <td class="px-4 py-3" :class="darkMode ? 'text-slate-400' : 'text-slate-600'">
              {{ user.email }}
            </td>
            <td class="px-4 py-3">
              <span 
                class="px-2 py-0.5 rounded-full text-xs font-bold uppercase border"
                :class="user.status === 'pending' ? 'bg-amber-500/20 text-amber-400 border-amber-500/30' : (user.status === 'rejected' ? 'bg-rose-500/20 text-rose-400 border-rose-500/30' : 'bg-emerald-500/20 text-emerald-500 border-emerald-500/30')"
              >
                {{ user.status || 'approved' }}
              </span>
            </td>
            <td class="px-4 py-3">
              <span 
                class="px-2 py-0.5 rounded-full text-xs font-bold uppercase border"
                :class="user.role === 'admin' ? 'bg-purple-500/20 text-purple-400 border-purple-500/30' : 'bg-emerald-500/20 text-emerald-500 border-emerald-500/30'"
              >
                {{ user.role || 'student' }}
              </span>
            </td>
            <td class="px-4 py-3">
              <button
                v-if="user.role !== 'admin'"
                @click="resetPassword(user)"
                class="px-2 py-0.5 rounded-lg text-xs font-bold border cursor-pointer border-sky-500/30 text-sky-500 hover:bg-sky-500/10"
              >
                Reset
              </button>
            </td>
            <td class="px-4 py-3 text-right text-xs font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-600'">
              {{ user.id.slice(0, 8) }}...
            </td>
          </tr>
          <tr v-if="filteredUsers.length === 0">
            <td colspan="8" class="py-8 text-center text-xs font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
              No residents matching search query "{{ userSearchQuery }}".
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <p v-if="resetDone" role="status" class="text-sm font-semibold text-emerald-700 dark:text-emerald-400">{{ resetDone }}</p>

    <CommonConfirmDialog
      :open="!!resetTarget"
      :title="resetTarget ? `Reset password for ${resetTarget.name}?` : ''"
      message="They will need the new password to sign in."
      confirm-label="Reset password"
      input-label="New password (at least 6 characters)"
      input-type="password"
      :busy="resetBusy"
      :error="resetError"
      @confirm="confirmReset"
      @cancel="resetTarget = null"
    />
  </div>
</template>
