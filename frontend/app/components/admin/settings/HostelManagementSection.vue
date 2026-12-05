<script setup>
import { ref, onMounted } from 'vue'
import {
  Building2,
  Server,
  Plus,
  RefreshCw,
  Wifi,
  WifiOff,
  X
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

const emit = defineEmits(['saved'])

// Hostel Hall Management
const hostelsList = ref([])
const hostelsLoading = ref(false)
const showAddHostelModal = ref(false)
const newHostel = ref({ name: '', code: '', description: '' })
const isCreatingHostel = ref(false)
const hostelErrorMessage = ref('')

const fetchHostels = async () => {
  if (!props.adminPin) return
  hostelsLoading.value = true
  try {
    const config = useRuntimeConfig()
    const apiBase = config.public?.apiBaseUrl || 'http://localhost:8000'
    const data = await $fetch(`${apiBase}/api/admin/hostels`, {
      headers: { 'X-Admin-PIN': props.adminPin }
    })
    hostelsList.value = data || []
  } catch (err) {
    console.error('Failed to fetch hostels:', err)
  } finally {
    hostelsLoading.value = false
  }
}

const handleCreateHostel = async () => {
  if (!newHostel.value.name.trim() || !newHostel.value.code.trim()) {
    hostelErrorMessage.value = 'Please provide both hostel name and code.'
    return
  }
  hostelErrorMessage.value = ''
  isCreatingHostel.value = true
  try {
    const config = useRuntimeConfig()
    const apiBase = config.public?.apiBaseUrl || 'http://localhost:8000'
    const id = newHostel.value.code.trim().toLowerCase().replace(/\s+/g, '-')
    await $fetch(`${apiBase}/api/admin/hostels`, {
      method: 'POST',
      headers: { 'X-Admin-PIN': props.adminPin },
      body: {
        id,
        name: newHostel.value.name.trim(),
        code: newHostel.value.code.trim().toUpperCase(),
        description: newHostel.value.description.trim() || undefined,
        is_active: true
      }
    })
    newHostel.value = { name: '', code: '', description: '' }
    showAddHostelModal.value = false
    emit('saved')
    await fetchHostels()
  } catch (err) {
    hostelErrorMessage.value = err.data?.detail || err.message || 'Failed to create hostel.'
  } finally {
    isCreatingHostel.value = false
  }
}

const toggleHostelActive = async (hostel) => {
  if (!props.adminPin) return
  try {
    const config = useRuntimeConfig()
    const apiBase = config.public?.apiBaseUrl || 'http://localhost:8000'
    await $fetch(`${apiBase}/api/admin/hostels/${hostel.id}`, {
      method: 'PUT',
      headers: { 'X-Admin-PIN': props.adminPin },
      body: { is_active: !hostel.is_active }
    })
    hostel.is_active = !hostel.is_active
    emit('saved')
  } catch (err) {
    console.error('Failed to toggle hostel active status:', err)
  }
}

// Cloud-Edge Bridge Health
const edgeHealthData = ref([])
const edgeHealthLoading = ref(false)

const fetchEdgeHealth = async () => {
  edgeHealthLoading.value = true
  try {
    const config = useRuntimeConfig()
    const apiBase = config.public?.apiBaseUrl || 'http://localhost:8000'
    const data = await $fetch(`${apiBase}/api/admin/settings`, {
      headers: props.adminPin ? { 'X-Admin-PIN': props.adminPin } : {}
    })
    edgeHealthData.value = data?.connected_edges || []
  } catch (err) {
    console.error('Failed to fetch edge bridge health:', err)
  } finally {
    edgeHealthLoading.value = false
  }
}

onMounted(() => {
  fetchHostels()
  fetchEdgeHealth()
})
</script>

<template>
  <div class="space-y-6">
    <!-- Hostel Hall Management -->
    <div
      :class="[
        'rounded-3xl p-6 border space-y-6 transition-all',
        darkMode ? 'bg-[#121824] border-white/10' : 'bg-white border-slate-200 shadow-xs'
      ]"
    >
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b pb-4" :class="darkMode ? 'border-white/10' : 'border-slate-100'">
        <div class="flex items-center gap-3">
          <div class="w-10 h-10 rounded-2xl bg-gradient-to-tr from-cyan-500 to-blue-600 flex items-center justify-center text-white shadow-sm">
            <Building2 class="w-5 h-5" />
          </div>
          <div>
            <h3 class="text-sm font-bold" :class="darkMode ? 'text-white' : 'text-slate-900'">
              Hostel halls
            </h3>
            <p class="text-[11px] font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
              Multi-hostel partition management. Appliances, registrations, and queues are strictly partitioned per hostel.
            </p>
          </div>
        </div>

        <div class="flex items-center gap-2">
          <button
            @click="showAddHostelModal = true"
            class="px-3.5 py-1.5 bg-sky-600 hover:bg-sky-500 text-white font-mono font-bold text-xs rounded-xl transition flex items-center gap-1.5 shadow-xs cursor-pointer active:scale-95"
          >
            <Plus class="w-3.5 h-3.5" />
            <span>Add Hostel Hall</span>
          </button>
        </div>
      </div>

      <!-- Hostel Cards Grid -->
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <div
          v-for="hostel in hostelsList"
          :key="hostel.id"
          class="p-4 rounded-2xl border transition flex flex-col justify-between"
          :class="darkMode ? 'bg-[#0a0e17] border-white/10' : 'bg-slate-50 border-slate-200/80'"
        >
          <div class="space-y-2">
            <div class="flex items-center justify-between">
              <span class="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-sky-500/15 text-sky-400 border border-sky-500/30">
                {{ hostel.code }}
              </span>
              <span
                class="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold"
                :class="hostel.is_active ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30' : 'bg-slate-500/15 text-slate-400 border border-slate-500/30'"
              >
                {{ hostel.is_active ? 'Active' : 'Inactive' }}
              </span>
            </div>
            <h4 class="text-sm font-bold font-mono" :class="darkMode ? 'text-white' : 'text-slate-900'">
              {{ hostel.name }}
            </h4>
            <p v-if="hostel.description" class="text-[11px] font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
              {{ hostel.description }}
            </p>
            <div class="text-[10px] font-mono text-slate-400">
              ID: <code class="text-sky-400 font-bold">{{ hostel.id }}</code>
            </div>
          </div>

          <div class="pt-3 mt-3 border-t flex items-center justify-between" :class="darkMode ? 'border-white/10' : 'border-slate-200/60'">
            <button
              @click="toggleHostelActive(hostel)"
              class="text-[11px] font-mono font-bold transition hover:underline cursor-pointer"
              :class="hostel.is_active ? 'text-amber-400 hover:text-amber-300' : 'text-emerald-400 hover:text-emerald-300'"
            >
              {{ hostel.is_active ? 'Deactivate' : 'Activate' }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Edge Gateways Health -->
    <div
      :class="[
        'rounded-3xl p-6 border space-y-6 transition-all',
        darkMode ? 'bg-[#121824] border-white/10' : 'bg-white border-slate-200 shadow-xs'
      ]"
    >
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b pb-4" :class="darkMode ? 'border-white/10' : 'border-slate-100'">
        <div class="flex items-center gap-3">
          <div class="w-10 h-10 rounded-2xl bg-gradient-to-tr from-emerald-500 to-teal-600 flex items-center justify-center text-white shadow-sm">
            <Server class="w-5 h-5" />
          </div>
          <div>
            <h3 class="text-sm font-bold" :class="darkMode ? 'text-white' : 'text-slate-900'">
              Hostel edge gateways
            </h3>
            <p class="text-[11px] font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
              Hostel LAN daemon bridges. Edge nodes poll smart plugs over local LAN and push state events to cloud.
            </p>
          </div>
        </div>

        <div class="flex items-center gap-2">
          <button
            @click="fetchEdgeHealth"
            :disabled="edgeHealthLoading"
            class="px-3 py-1.5 border font-mono font-bold text-xs rounded-xl transition flex items-center gap-1.5 active:scale-95 cursor-pointer disabled:opacity-50"
            :class="darkMode ? 'border-white/10 text-slate-300 hover:text-white hover:bg-slate-800' : 'border-slate-200 text-slate-600 hover:text-slate-900 hover:bg-slate-100'"
          >
            <RefreshCw class="w-3 h-3" :class="{ 'animate-spin': edgeHealthLoading }" />
            <span>Refresh Gateways</span>
          </button>
        </div>
      </div>

      <!-- Edge Nodes List -->
      <div v-if="edgeHealthData && edgeHealthData.length > 0" class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div
          v-for="edge in edgeHealthData"
          :key="edge.hostel_id"
          class="p-4 rounded-2xl border space-y-3"
          :class="darkMode ? 'bg-[#0a0e17] border-white/10' : 'bg-slate-50 border-slate-200/80'"
        >
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-2">
              <span class="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse" />
              <span class="font-mono font-bold text-xs" :class="darkMode ? 'text-white' : 'text-slate-900'">
                Hostel: {{ edge.hostel_id }}
              </span>
            </div>
            <span class="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">
              Online
            </span>
          </div>

          <div class="space-y-1.5 text-xs font-mono" :class="darkMode ? 'text-slate-300' : 'text-slate-600'">
            <div class="flex justify-between">
              <span class="text-slate-400">Remote IP:</span>
              <span class="font-bold font-mono">{{ edge.client_ip || 'LAN Bridge' }}</span>
            </div>
            <div class="flex justify-between">
              <span class="text-slate-400">Smart Plugs Configured:</span>
              <span class="font-bold font-mono text-sky-400">{{ edge.plugs_count || 0 }} Plugs</span>
            </div>
            <div class="flex justify-between">
              <span class="text-slate-400">Last Telemetry Snapshot:</span>
              <span class="font-bold font-mono text-emerald-400">{{ edge.has_cached_snapshot ? 'Live Cached' : 'Awaiting Push' }}</span>
            </div>
          </div>
        </div>
      </div>

      <div
        v-else
        class="p-6 rounded-2xl border text-center space-y-2"
        :class="darkMode ? 'bg-[#0a0e17] border-white/10 text-slate-400' : 'bg-slate-50 border-slate-200/80 text-slate-500'"
      >
        <WifiOff class="w-8 h-8 mx-auto text-amber-500/80" />
        <h4 class="text-xs font-mono font-bold text-slate-300">No Edge Nodes Currently Connected</h4>
        <p class="text-[11px] font-mono max-w-md mx-auto leading-relaxed">
          The cloud is serving cached and database appliance records. Start the local edge daemon on the hostel raspberry pi or gateway:
          <br />
          <code class="text-sky-400 bg-black/30 px-2 py-0.5 rounded mt-1 inline-block">python -m app.edge_daemon</code>
        </p>
      </div>
    </div>

    <!-- Add Hostel Modal -->
    <div
      v-if="showAddHostelModal"
      v-dialog="{ close: () => (showAddHostelModal = false), label: 'Add hostel' }" class="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4"
    >
      <div
        class="w-full max-w-md rounded-3xl p-6 border shadow-2xl space-y-4"
        :class="darkMode ? 'bg-[#121824] border-white/15 text-white' : 'bg-white border-slate-200 text-slate-900'"
      >
        <div class="flex items-center justify-between border-b pb-3" :class="darkMode ? 'border-white/10' : 'border-slate-100'">
          <div class="flex items-center gap-2">
            <Building2 class="w-4 h-4 text-sky-500" />
            <h3 class="text-sm font-mono font-bold">Add New Hostel Hall</h3>
          </div>
          <button aria-label="Close" @click="showAddHostelModal = false" class="text-slate-400 hover:text-white cursor-pointer">
            <X class="w-4 h-4" />
          </button>
        </div>

        <div v-if="hostelErrorMessage" class="p-3 rounded-xl bg-rose-500/15 border border-rose-500/30 text-rose-400 text-xs font-mono">
          {{ hostelErrorMessage }}
        </div>

        <form @submit.prevent="handleCreateHostel" class="space-y-3 font-mono text-xs">
          <div>
            <label class="block font-bold text-[11px] mb-1 text-slate-400" for="hostelmanagementsection-f1">Hostel Full Name</label>
            <input id="hostelmanagementsection-f1"
              v-model="newHostel.name"
              type="text"
              required
              placeholder="e.g. Block C • Ramanujan Hall"
              class="w-full px-3.5 py-2.5 rounded-xl border focus:outline-none focus:border-sky-500"
              :class="darkMode ? 'bg-[#0a0e17] border-white/10 text-white' : 'bg-slate-50 border-slate-200'"
            />
          </div>

          <div>
            <label class="block font-bold text-[11px] mb-1 text-slate-400" for="hostelmanagementsection-f2">Hostel Code / Identifier</label>
            <input id="hostelmanagementsection-f2"
              v-model="newHostel.code"
              type="text"
              required
              placeholder="e.g. BLOCK-C"
              class="w-full px-3.5 py-2.5 rounded-xl border uppercase focus:outline-none focus:border-sky-500"
              :class="darkMode ? 'bg-[#0a0e17] border-white/10 text-white' : 'bg-slate-50 border-slate-200'"
            />
          </div>

          <div>
            <label class="block font-bold text-[11px] mb-1 text-slate-400" for="hostelmanagementsection-f3">Description (Optional)</label>
            <input id="hostelmanagementsection-f3"
              v-model="newHostel.description"
              type="text"
              placeholder="e.g. Senior Residence Wing"
              class="w-full px-3.5 py-2.5 rounded-xl border focus:outline-none focus:border-sky-500"
              :class="darkMode ? 'bg-[#0a0e17] border-white/10 text-white' : 'bg-slate-50 border-slate-200'"
            />
          </div>

          <div class="flex items-center justify-end gap-2 pt-3 border-t" :class="darkMode ? 'border-white/10' : 'border-slate-100'">
            <button
              type="button"
              @click="showAddHostelModal = false"
              class="px-4 py-2 rounded-xl border text-xs font-mono font-bold cursor-pointer"
              :class="darkMode ? 'border-white/10 text-slate-400 hover:text-white' : 'border-slate-200 text-slate-600 hover:text-slate-900'"
            >
              Cancel
            </button>
            <button
              type="submit"
              :disabled="isCreatingHostel"
              class="px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-500 text-white font-mono font-bold text-xs shadow-xs disabled:opacity-50 cursor-pointer"
            >
              {{ isCreatingHostel ? 'Creating...' : 'Create Hostel' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>
