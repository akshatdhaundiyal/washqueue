<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { CheckCircle2, RefreshCw, Radio, Home, LogIn, Sparkles } from 'lucide-vue-next'
import AppSidebar from '~/components/hub/AppSidebar.vue'
import AppTopHeader from '~/components/hub/AppTopHeader.vue'
import HomeHeroMachine from '~/components/hub/HomeHeroMachine.vue'
import OverviewCards from '~/components/hub/OverviewCards.vue'
import ApplianceCard from '~/components/hub/ApplianceCard.vue'
import ResidentProfileView from '~/components/hub/ResidentProfileView.vue'
import SettingsModal from '~/components/hub/SettingsModal.vue'
import MobileBottomNav from '~/components/hub/MobileBottomNav.vue'
import MachineStatusModal from '~/components/hub/MachineStatusModal.vue'

// Configuration & Theme
const config = useRuntimeConfig()
const apiBase = config.public?.apiBaseUrl || 'http://localhost:8000'

// Hostel Branding
const {
  institutionName,
  hostelName,
  selectedHostelId,
  availableHostels,
  selectHostel,
  fetchAvailableHostels,
  fetchBranding
} = useHostelBranding()

// Persistent Theme Synchronization
const { isDark: darkMode, toggleTheme, setTheme } = useAppTheme()

// Localized Timezone Management
const {
  formatDate,
  formatTime,
  parseToUtcDate,
  getTimezoneAbbr
} = useAppTimezone()

// Navigation & Modal State
const activeTab = ref('home') // 'home' | 'machines' | 'profile'
const showSettings = ref(false)
const toast = ref(null)
const filterType = ref('all') // 'all' | 'washers' | 'dryers' | 'free' | 'uncollected'
const pushAlertEnabled = ref(true)
const anonymousBuzzEnabled = ref(true)

// Typical cycle length by machine type; shown only as an estimate
const typicalMinutes = (type) => (type === 'dryer' ? 60 : 45)

// Helper to humanize cycle stage from power and elapsed time.
// Machines without a smart plug cannot report a stage or an end time, so say so.
const getCycleStageInfo = (powerW, elapsedMin, isUncollected = false, type = 'washer', hasPlug = true) => {
  const neutral = 'bg-slate-500/10 text-slate-600 dark:text-slate-300 border-slate-500/20'
  if (isUncollected) {
    return {
      stage: 'Cycle finished • Uncollected',
      badgeClass: 'bg-amber-500/10 text-amber-700 dark:text-amber-400 border-amber-500/20',
      remainingMin: 0
    }
  }
  if (!hasPlug) {
    return { stage: 'In use • progress not tracked', badgeClass: neutral, remainingMin: null }
  }
  const remaining = Math.max(0, typicalMinutes(type) - (elapsedMin || 0))
  const notStarted = (elapsedMin || 0) <= 2
  const sky = 'bg-sky-500/10 text-sky-700 dark:text-sky-400 border-sky-500/20'
  const idle = 'bg-indigo-500/10 text-indigo-700 dark:text-indigo-400 border-indigo-500/20'

  if (type === 'dryer') {
    if (powerW >= 150.0) return { stage: 'Drying', badgeClass: sky, remainingMin: remaining }
    return { stage: notStarted ? 'Ready • Start the dryer' : 'Paused or cooling down', badgeClass: idle, remainingMin: remaining }
  }
  if (powerW >= 150.0) return { stage: 'Washing', badgeClass: sky, remainingMin: remaining }
  if (powerW >= 5.0) {
    return { stage: 'Filling or rinsing', badgeClass: 'bg-cyan-500/10 text-cyan-700 dark:text-cyan-400 border-cyan-500/20', remainingMin: remaining }
  }
  if (powerW > 0.0) return { stage: notStarted ? 'Ready • Start the machine' : 'Soaking pause', badgeClass: idle, remainingMin: remaining }
  return {
    stage: notStarted ? 'Ready • Start the machine' : elapsedMin > 35 ? 'Final spin down' : 'Soaking pause',
    badgeClass: idle,
    remainingMin: remaining
  }
}

// User's Claimed Active Appliance
const myMachine = ref({
  claimed: false,
  id: null,
  name: '',
  location: 'Block B • 2nd Floor',
  isOn: false,
  runningMinutes: 0,
  cycleStage: 'In use',
  stageBadgeClass: 'bg-sky-500/10 text-sky-700 dark:text-sky-400 border-sky-500/20',
  remainingMinutes: 30,
  startedAt: '',
  notifyWhenOff: false
})

// State of all appliances with inline buzz counters & smart telemetry
const machines = ref([])

const filterTabs = [
  { id: 'all', label: 'All' },
  { id: 'washers', label: 'Washers' },
  { id: 'dryers', label: 'Dryers' },
  { id: 'free', label: 'Available' },
  { id: 'uncollected', label: 'Uncollected' }
]

// Toast notification trigger
let toastTimer = null
const showToast = (msg) => {
  if (toastTimer) clearTimeout(toastTimer)
  toast.value = msg
  toastTimer = setTimeout(() => {
    toast.value = null
  }, 3500)
}

// Formatted current date string
const formattedDate = computed(() => {
  return formatDate(new Date())
})

// Honest hardware summary for the header chip (instead of a hardcoded "connected")
const plugSummary = computed(() => {
  const withPlug = machines.value.filter(m => m.hasPlug)
  if (withPlug.length === 0) return 'No smart plugs linked · status comes from bookings'
  const online = withPlug.filter(m => m.isPlugOnline).length
  return `${online} of ${withPlug.length} smart plugs online`
})

// User and Hostel resolution
const currentUser = ref(null)

const loadCurrentUser = () => {
  if (typeof localStorage === 'undefined') return null
  try {
    const raw = localStorage.getItem('washqueue_student_user')
    currentUser.value = raw ? JSON.parse(raw) : null
    return currentUser.value
  } catch (e) {
    currentUser.value = null
    return null
  }
}

const authHeaders = (u) => (u?.token ? { Authorization: `Bearer ${u.token}` } : {})

const getCurrentUser = () => {
  return currentUser.value || loadCurrentUser()
}

const currentHostelId = computed(() => {
  const user = getCurrentUser()
  return user?.hostel_id || selectedHostelId.value || availableHostels.value[0]?.id || ''
})

const currentHostelName = computed(() => {
  const found = availableHostels.value.find(h => h.id === currentHostelId.value)
  if (found) return found.name
  const user = getCurrentUser()
  return user?.hostel || hostelName.value || availableHostels.value[0]?.name || ''
})

const isRefreshing = ref(false)
const lastSyncTime = ref(null)

const refreshMachines = async () => {
  if (isRefreshing.value) return
  isRefreshing.value = true
  try {
    const hostelId = currentHostelId.value
    await $fetch(`${apiBase}/api/machines/refresh?hostel_id=${encodeURIComponent(hostelId)}`, {
      method: 'POST'
    })
    await fetchBackendData()
    showToast('Appliance statuses refreshed from hostel smart plugs!')
  } catch (err) {
    await fetchBackendData()
    showToast('Updated from cloud cache.')
  } finally {
    isRefreshing.value = false
  }
}

// Synchronize machine status and active bookings with backend API or Supabase
const fetchBackendData = async () => {
  try {
    const hostelId = currentHostelId.value
    const nuxtApp = useNuxtApp()
    const supabase = nuxtApp.$supabase
    let data = null

    if (supabase) {
      try {
        const { data: dbMachines, error } = await supabase
          .from('machines')
          .select(`
            id, name, status, hostel_id,
            bookings (id, user_id, started_at, estimated_end_at, cleared_at)
          `)
        if (!error && dbMachines && dbMachines.length > 0) {
          data = dbMachines.map(m => {
            const activeBooking = m.bookings?.find(b => !b.cleared_at) || null
            return {
              id: m.id,
              name: m.name,
              status: m.status,
              hostel_id: m.hostel_id,
              active_booking: activeBooking,
              is_plug_online: m.status !== 'offline',
              latest_power_w: 0.0
            }
          })
        }
      } catch (sbErr) {
        // Fallback to REST API
      }
    }

    if (!data) {
      data = await $fetch(`${apiBase}/api/machines?hostel_id=${encodeURIComponent(hostelId)}`)
    }

    lastSyncTime.value = new Date()
    if (data && Array.isArray(data)) {
      machines.value = data.map((m) => {
        const powerW = m.latest_power_w ?? 0
        const hasPlug = m.is_plug_online !== null && m.is_plug_online !== undefined
        const hardwareOffline = m.is_plug_online === false || m.status === 'offline'
        const isPlugOnline = !hardwareOffline
        const isBooked = m.status === 'in_use' || !!m.active_booking
        const isMotorRunning = isPlugOnline && powerW >= 10.0
        const isUncollected = isPlugOnline && (m.status === 'idle_full' || m.status === 'uncollected')
        
        let elapsed = 0
        if (m.active_booking?.started_at) {
          const startedUtc = parseToUtcDate(m.active_booking.started_at)
          if (startedUtc) {
            elapsed = Math.max(0, Math.floor((Date.now() - startedUtc.getTime()) / 60000))
          }
        }

        const machineType = m.type || (m.name.toLowerCase().includes('dryer') ? 'dryer' : 'washer')
        const stageInfo = getCycleStageInfo(powerW, elapsed, isUncollected, machineType, hasPlug)
        // A booking outranks hardware state: someone holds this machine even if its plug is unreachable
        const machineStatus = isUncollected ? 'uncollected' : (isBooked || isMotorRunning) ? 'in-use' : hardwareOffline ? 'offline' : 'available'

        return {
          id: m.id,
          name: m.name,
          type: machineType,
          location: m.location || `${currentHostelName.value} • 2nd Floor`,
          isOn: isMotorRunning,
          status: machineStatus,
          isPlugOnline: isPlugOnline,
          hasPlug: hasPlug,
          runningMinutes: elapsed,
          cycleStage: !isPlugOnline ? (isBooked ? 'Booked · plug offline, status may lag' : 'Plug unplugged or offline') : stageInfo.stage,
          stageBadgeClass: !isPlugOnline ? 'bg-slate-500/10 text-slate-600 dark:text-slate-400 border-slate-500/20' : stageInfo.badgeClass,
          remainingMinutes: !isPlugOnline ? 0 : stageInfo.remainingMin,
          finishedAgoMin: isUncollected ? (m.finished_ago_min || 0) : undefined,
          powerDraw: !isPlugOnline ? '0W' : `${powerW.toFixed(0)}W`,
          nudgesSent: m.nudges_sent ?? 0,
          myBuzzed: false,
          active_booking: m.active_booking,
          queue: m.queue || []
        }
      })

      // Keep opened detail modal in sync
      if (isDetailModalOpen.value && selectedMachineForDetail.value) {
        selectedMachineForDetail.value = machines.value.find(m => m.id === selectedMachineForDetail.value.id) || selectedMachineForDetail.value
      }

      // Check if current user has an active booking on any machine
      const userObj = getCurrentUser()
      const currentUserId = userObj?.id

      const prevWasRunning = myMachine.value.claimed && myMachine.value.isOn

      const myActiveMachine = data.find(m => m.active_booking && currentUserId && m.active_booking.user_id === currentUserId)
      if (myActiveMachine && myActiveMachine.active_booking) {
        const startedUtc = parseToUtcDate(myActiveMachine.active_booking.started_at)
        const elapsedMin = startedUtc ? Math.max(0, Math.floor((Date.now() - startedUtc.getTime()) / 60000)) : 0
        const pwr = myActiveMachine.latest_power_w ?? 0
        const isMotorRunning = pwr >= 10.0
        const isUncoll = myActiveMachine.status === 'idle_full' || myActiveMachine.status === 'uncollected'
        const myType = myActiveMachine.type || (myActiveMachine.name.toLowerCase().includes('dryer') ? 'dryer' : 'washer')
        const myHasPlug = myActiveMachine.is_plug_online !== null && myActiveMachine.is_plug_online !== undefined
        const stageInfo = getCycleStageInfo(pwr, elapsedMin, isUncoll, myType, myHasPlug)
        myMachine.value = {
          claimed: true,
          id: myActiveMachine.id,
          name: myActiveMachine.name,
          type: myType,
          hasPlug: myHasPlug,
          location: `${currentHostelName.value} • 2nd Floor`,
          isOn: isMotorRunning,
          isCompleted: isUncoll,
          runningMinutes: elapsedMin,
          cycleStage: stageInfo.stage,
          stageBadgeClass: stageInfo.badgeClass,
          remainingMinutes: stageInfo.remainingMin,
          powerDraw: `${pwr.toFixed(0)}W`,
          startedAt: formatTime(startedUtc),
          notifyWhenOff: true
        }

        // Completion alert prompt for resident
        if (prevWasRunning && !myMachine.value.isOn && pushAlertEnabled.value) {
          showToast('🧺 Your laundry is done! Please collect within 15 minutes to avoid being buzzed.')
        }
      } else if (!myMachine.value.id || !data.some(m => m.id === myMachine.value.id && m.active_booking)) {
        myMachine.value.claimed = false
      }
    }
  } catch (err) {
    // Graceful offline fallback
  }
}

// Live timer tick for minutes elapsed
let intervalId = null
onMounted(async () => {
  loadCurrentUser()
  await Promise.all([
    fetchAvailableHostels(apiBase),
    fetchBranding(apiBase)
  ])
  fetchBackendData()

  intervalId = setInterval(() => {
    if (myMachine.value.claimed && myMachine.value.isOn) {
      myMachine.value.runningMinutes += 1
      if (myMachine.value.remainingMinutes != null) {
        myMachine.value.remainingMinutes = Math.max(0, typicalMinutes(myMachine.value.type) - myMachine.value.runningMinutes)
      }
    }

    machines.value = machines.value.map((m) => {
      if (m.isOn) {
        const nextRun = m.runningMinutes + 1
        return {
          ...m,
          runningMinutes: nextRun,
          remainingMinutes: m.remainingMinutes == null ? null : Math.max(0, typicalMinutes(m.type) - nextRun)
        }
      }
      if (m.status === 'uncollected' && m.finishedAgoMin !== undefined) {
        return { ...m, finishedAgoMin: m.finishedAgoMin + 1 }
      }
      return m
    })
  }, 60000)
})

onUnmounted(() => {
  if (intervalId) clearInterval(intervalId)
  if (toastTimer) clearTimeout(toastTimer)
})

// Claim & Book an available machine
const handleClaimMachine = async (machine) => {
  if (machine.status === 'offline') {
    showToast('This machine is currently unplugged or offline.')
    return
  }
  const user = getCurrentUser()
  if (!user || !user.id) {
    showToast('Please sign in to claim a machine.')
    navigateTo('/login')
    return
  }

  const prevMachines = [...machines.value]
  const prevMyMachine = { ...myMachine.value }

  const startTime = formatTime(new Date())
  const pwr = machine.latest_power_w || 0.0
  const isMotorRunning = pwr >= 10.0
  const stageInfo = isMotorRunning
    ? getCycleStageInfo(pwr, 0, false, machine.type, machine.hasPlug !== false)
    : machine.hasPlug === false
      ? getCycleStageInfo(0, 0, false, machine.type, false)
      : {
          stage: machine.type === 'dryer' ? 'Ready • Start the dryer' : 'Ready • Start the machine',
          badgeClass: 'bg-indigo-500/10 text-indigo-700 dark:text-indigo-400 border-indigo-500/20',
          remainingMin: typicalMinutes(machine.type)
        }

  machines.value = machines.value.map((m) =>
    m.id === machine.id
      ? {
          ...m,
          isOn: isMotorRunning,
          status: 'in-use',
          runningMinutes: 0,
          cycleStage: stageInfo.stage,
          stageBadgeClass: stageInfo.badgeClass,
          remainingMinutes: stageInfo.remainingMin,
          powerDraw: `${pwr.toFixed(0)}W`
        }
      : m
  )

  myMachine.value = {
    claimed: true,
    id: machine.id,
    name: machine.name,
    type: machine.type,
    hasPlug: machine.hasPlug,
    location: machine.location || `${currentHostelName.value} • 2nd Floor`,
    isOn: isMotorRunning,
    isCompleted: false,
    runningMinutes: 0,
    cycleStage: stageInfo.stage,
    stageBadgeClass: stageInfo.badgeClass,
    remainingMinutes: stageInfo.remainingMin,
    powerDraw: `${pwr.toFixed(0)}W`,
    startedAt: startTime,
    notifyWhenOff: true
  }

  activeTab.value = 'home'

  try {
    const nuxtApp = useNuxtApp()
    const supabase = nuxtApp.$supabase
    if (supabase) {
      const { data, error } = await supabase.rpc('claim_machine', {
        p_machine_id: machine.id,
        p_user_id: user.id,
        p_duration_minutes: 45
      })
      if (error) throw error
    } else {
      await $fetch(`${apiBase}/api/machines/${machine.id}/claim`, {
        method: 'POST',
        headers: authHeaders(user),
        body: { user_id: user.id, duration_minutes: 45 }
      })
    }
    showToast(`Claimed & booked ${machine.name}! You have 15 mins to load and start the machine 🧼`)
    await fetchBackendData()
  } catch (e) {
    machines.value = prevMachines
    myMachine.value = prevMyMachine
    const errorMsg = e.data?.detail || e.message || 'Failed to claim machine.'
    showToast(`Cannot claim: ${errorMsg}`)
  }
}

// Release active load
const handleReleaseMachine = async () => {
  const machineId = myMachine.value.id
  const user = getCurrentUser()

  if (machineId) {
    machines.value = machines.value.map((m) =>
      m.id === machineId
        ? {
            ...m,
            isOn: false,
            status: 'available',
            runningMinutes: 0,
            cycleStage: '',
            remainingMinutes: 0,
            powerDraw: '0W'
          }
        : m
    )
  }

  myMachine.value = {
    claimed: false,
    id: null,
    name: '',
    location: '',
    isOn: false,
    runningMinutes: 0,
    cycleStage: 'In use',
    stageBadgeClass: 'bg-sky-500/10 text-sky-700 dark:text-sky-400 border-sky-500/20',
    remainingMinutes: 0,
    powerDraw: '0W',
    startedAt: '',
    notifyWhenOff: false
  }

  showToast('Released machine. Marked as available.')

  if (machineId && user?.id) {
    try {
      const nuxtApp = useNuxtApp()
      const supabase = nuxtApp.$supabase
      if (supabase) {
        await supabase.rpc('clear_machine', {
          p_machine_id: machineId,
          p_user_id: user.id
        })
      } else {
        await $fetch(`${apiBase}/api/machines/${machineId}/clear`, {
          method: 'POST',
          headers: authHeaders(user),
          body: { user_id: user.id }
        })
      }
    } catch (e) {
      // Offline local state already updated
    }
  }
}

// Inline Buzz / Nudge Trigger
const handleSendBuzz = async (machineId, machineName, isUncollected = false) => {
  const user = getCurrentUser()

  machines.value = machines.value.map((m) =>
    m.id === machineId
      ? { ...m, nudgesSent: (m.nudgesSent || 0) + 1, myBuzzed: true }
      : m
  )

  if (isUncollected) {
    showToast(`Friendly reminder sent to ${machineName}'s owner to collect clothes 🧺`)
  } else {
    showToast(`Buzzed ${machineName}! Resident notified to check their load ⚡`)
  }

  try {
    await $fetch(`${apiBase}/api/machines/${machineId}/ping`, {
      method: 'POST',
      headers: authHeaders(user),
      body: { user_id: user?.id, target: 'occupant' }
    })
  } catch (e) {
    // Offline local state already updated
  }
}

// Machine Status Drawer / Modal State
const selectedMachineForDetail = ref(null)
const isDetailModalOpen = ref(false)

const openMachineDetail = (machine) => {
  selectedMachineForDetail.value = machine
  isDetailModalOpen.value = true
}

// Join / Leave Virtual Waitlist Queue
const handleJoinQueue = async (machine) => {
  const user = getCurrentUser()
  if (!user || !user.id) {
    showToast('Please sign in to join the waitlist.')
    navigateTo('/login')
    return
  }

  try {
    await $fetch(`${apiBase}/api/machines/${machine.id}/queue/join`, {
      method: 'POST',
      headers: authHeaders(user),
      body: { user_id: user.id }
    })
    showToast(`Joined waitlist for ${machine.name}! You'll be alerted when free 📋`)
    await fetchBackendData()
    if (selectedMachineForDetail.value?.id === machine.id) {
      selectedMachineForDetail.value = machines.value.find(m => m.id === machine.id) || selectedMachineForDetail.value
    }
  } catch (err) {
    const msg = err?.data?.detail || 'Could not join waitlist'
    showToast(msg)
  }
}

const handleLeaveQueue = async (machine) => {
  const user = getCurrentUser()
  if (!user || !user.id) return

  try {
    await $fetch(`${apiBase}/api/machines/${machine.id}/queue/leave`, {
      method: 'POST',
      headers: authHeaders(user),
      body: { user_id: user.id }
    })
    showToast(`Left waitlist for ${machine.name}.`)
    await fetchBackendData()
    if (selectedMachineForDetail.value?.id === machine.id) {
      selectedMachineForDetail.value = machines.value.find(m => m.id === machine.id) || selectedMachineForDetail.value
    }
  } catch (err) {
    const msg = err?.data?.detail || 'Could not leave waitlist'
    showToast(msg)
  }
}

// Helper to switch filter and tab simultaneously
const setFilterAndNavigate = (type) => {
  filterType.value = type
  activeTab.value = 'machines'
}

// Calculated Summary Stats
const freeMachinesCount = computed(() => machines.value.filter((m) => m.status === 'available').length)
const runningMachinesCount = computed(() => machines.value.filter((m) => m.status === 'in-use').length)
const uncollectedCount = computed(() => machines.value.filter((m) => m.status === 'uncollected').length)

// Filtered Machines List
const filteredMachines = computed(() => {
  return machines.value.filter((m) => {
    if (filterType.value === 'washers') return m.type === 'washer'
    if (filterType.value === 'dryers') return m.type === 'dryer'
    if (filterType.value === 'free') return m.status === 'available'
    if (filterType.value === 'uncollected') return m.status === 'uncollected'
    return true
  })
})

// Real-time Local Edge WebSocket live stream listener
const { isConnected: isWsConnected } = useLocalWebSocket(apiBase, (event) => {
  if (event.type === 'telemetry_update' && event.plug_id) {
    const powerW = event.telemetry?.power_w || 0.0
    const isOnline = event.is_online !== false
    // Dynamically update cycle stages on active machines
    machines.value = machines.value.map((m) => {
      if (m.id === event.plug_id) {
        if (!isOnline) {
          return {
            ...m,
            isOn: false,
            status: 'offline',
            isPlugOnline: false,
            cycleStage: '🔌 Plug Unplugged / Offline',
            stageBadgeClass: 'bg-slate-500/10 text-slate-600 dark:text-slate-400 border-slate-500/20',
            powerDraw: '0W'
          }
        }
        const isMotorRunning = powerW >= 10.0
        const stageInfo = getCycleStageInfo(powerW, m.runningMinutes, m.status === 'uncollected')
        return {
          ...m,
          isOn: isMotorRunning,
          cycleStage: stageInfo.stage,
          stageBadgeClass: stageInfo.badgeClass,
          powerDraw: `${powerW.toFixed(0)}W`
        }
      }
      return m
    })
    if (myMachine.value.claimed && myMachine.value.id === event.plug_id) {
      if (!isOnline) {
        myMachine.value.isOn = false
        myMachine.value.cycleStage = '🔌 Plug Unplugged / Offline'
        myMachine.value.stageBadgeClass = 'bg-slate-500/10 text-slate-600 dark:text-slate-400 border-slate-500/20'
        myMachine.value.powerDraw = '0W'
      } else {
        const stageInfo = getCycleStageInfo(powerW, myMachine.value.runningMinutes)
        myMachine.value.isOn = powerW >= 10.0
        myMachine.value.powerDraw = `${powerW.toFixed(0)}W`
        myMachine.value.cycleStage = stageInfo.stage
        myMachine.value.stageBadgeClass = stageInfo.badgeClass
      }
    }
    if (isDetailModalOpen.value && selectedMachineForDetail.value?.id === event.plug_id) {
      selectedMachineForDetail.value = machines.value.find(m => m.id === event.plug_id) || selectedMachineForDetail.value
    }
  } else if (event.type === 'machine_status_change') {
    fetchBackendData()
  }
}, () => ({ token: getCurrentUser()?.token }))
</script>

<template>
  <div
    :class="[
      'min-h-screen flex flex-col md:flex-row font-sans antialiased transition-colors duration-200',
      darkMode ? 'bg-[#0c0e14] text-slate-100' : 'bg-[#f6f8fa] text-slate-900'
    ]"
  >
    <!-- Floating Toast Notification -->
    <div
      v-if="toast"
      class="fixed top-5 right-5 z-50 bg-[#161a22] text-white px-5 py-3 rounded-full text-xs font-semibold shadow-2xl flex items-center gap-2.5 animate-bounce border border-white/15"
    >
      <CheckCircle2 class="w-4 h-4 text-emerald-400 shrink-0" />
      <span class="tracking-tight text-white">{{ toast }}</span>
    </div>

    <!-- 1. DESKTOP LEFT SIDEBAR -->
    <AppSidebar
      :active-tab="activeTab"
      :free-machines-count="freeMachinesCount"
      :my-machine="myMachine"
      :dark-mode="darkMode"
      @update:active-tab="activeTab = $event"
      @open-settings="showSettings = true"
      @set-theme="setTheme($event)"
    />

    <!-- RIGHT COLUMN: TOP HEADER + MAIN CONTENT -->
    <div class="flex-1 flex flex-col min-w-0">
      <!-- 2. TOP HEADER (Mobile & Desktop) -->
      <AppTopHeader
        :active-tab="activeTab"
        :my-machine="myMachine"
        :dark-mode="darkMode"
        :formatted-date="formattedDate"
        :plug-summary="plugSummary"
        @open-settings="showSettings = true"
        @view-profile="activeTab = 'profile'"
        @notify-click="showToast(lastSyncTime ? `Last updated ${Math.max(0, Math.round((Date.now() - lastSyncTime.getTime()) / 1000))}s ago` : 'Not updated yet')"
      />

      <!-- MAIN CONTENT DASHBOARD -->
      <main class="flex-1 min-w-0 overflow-y-auto p-4 sm:p-6 lg:p-10 pb-24 md:pb-10">
        <div class="max-w-6xl mx-auto space-y-6">

          <!-- Guest / Unauthenticated Notice Banner -->
          <div
            v-if="!currentUser"
            class="p-4 rounded-2xl border flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-xs"
            :class="darkMode ? 'bg-sky-950/30 border-sky-800/50 text-sky-200' : 'bg-sky-50 border-sky-200 text-sky-900'"
          >
            <div class="flex items-center gap-3">
              <div class="p-2 rounded-xl bg-sky-500/20 text-sky-400 shrink-0">
                <Sparkles class="w-4 h-4" />
              </div>
              <div class="text-xs">
                <strong class="font-bold block">Browsing in Guest Mode</strong>
                <span :class="darkMode ? 'text-sky-300/80' : 'text-sky-700'">Sign in with your room number to claim machines, set alerts, and join waitlists.</span>
              </div>
            </div>

            <div class="flex items-center gap-2 shrink-0">
              <NuxtLink
                to="/"
                class="px-3 py-1.5 rounded-xl text-xs font-semibold border transition"
                :class="darkMode ? 'border-sky-700/60 hover:bg-sky-900/40 text-sky-300' : 'border-sky-300 hover:bg-sky-100 text-sky-800'"
              >
                Campus Home
              </NuxtLink>
              <NuxtLink
                to="/login"
                class="px-3.5 py-1.5 rounded-xl text-xs font-bold bg-sky-600 hover:bg-sky-500 text-white transition flex items-center gap-1.5 shadow-xs"
              >
                <LogIn class="w-3.5 h-3.5" />
                <span>Resident Sign In</span>
              </NuxtLink>
            </div>
          </div>

          <!-- Dynamic Page Title Banner -->
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h2 class="text-xl sm:text-2xl font-black tracking-tight text-slate-900 dark:text-white">
                {{ activeTab === 'home' ? 'Here’s your active laundry status' : activeTab === 'machines' ? 'Hostel Laundry Appliances' : 'Resident Profile' }}
              </h2>
              <p class="text-xs sm:text-sm text-slate-600 dark:text-slate-400 mt-0.5">
                {{ activeTab === 'home' ? `${currentHostelName} • Real-time live status` : activeTab === 'machines' ? `${currentHostelName} • Claim free units or nudge finished loads` : `${currentHostelName} Resident Profile` }}
              </p>
            </div>

            <!-- Top Actions: Return Home + Refresh -->
            <div class="flex items-center gap-2">
              <NuxtLink
                to="/"
                class="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-bold border transition shadow-xs cursor-pointer"
                :class="darkMode ? 'bg-slate-800/60 border-slate-700/80 text-slate-300 hover:text-white' : 'bg-white border-slate-200 text-slate-700 hover:text-slate-900'"
              >
                <Home class="w-3.5 h-3.5 text-slate-400" />
                <span>Home</span>
              </NuxtLink>

              <button
                @click="refreshMachines"
                :disabled="isRefreshing"
                class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold border transition shadow-xs cursor-pointer active:scale-95 disabled:opacity-60"
                :class="darkMode ? 'bg-slate-800/90 border-slate-700/80 text-slate-200 hover:text-white hover:bg-slate-700' : 'bg-white border-slate-200 text-slate-700 hover:text-slate-900 hover:bg-slate-50'"
              >
                <RefreshCw class="w-3.5 h-3.5 text-sky-500" :class="{ 'animate-spin': isRefreshing }" />
                <span>{{ isRefreshing ? 'Refreshing Hub...' : 'Refresh Status' }}</span>
              </button>
            </div>
          </div>

          <!-- TAB 1: HOME VIEW -->
          <div v-if="activeTab === 'home'" class="space-y-6 animate-fadeIn">
            <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
              <!-- 3. Hero Active Machine (Cols 1-7) -->
              <div class="lg:col-span-7">
                <HomeHeroMachine
                  :my-machine="myMachine"
                  :dark-mode="darkMode"
                  @release-machine="handleReleaseMachine"
                  @browse-machines="activeTab = 'machines'"
                  @toggle-notify="showToast(myMachine.notifyWhenOff ? 'Notification already set for completion 🔔' : 'Alert configured!')"
                  @view-details="openMachineDetail(machines.find(m => m.id === myMachine.id) || myMachine)"
                />
              </div>

              <!-- 4. Overview Cards (Cols 8-12) -->
              <div class="lg:col-span-5">
                <OverviewCards
                  :free-machines-count="freeMachinesCount"
                  :running-machines-count="runningMachinesCount"
                  :uncollected-count="uncollectedCount"
                  :dark-mode="darkMode"
                  @navigate-filter="setFilterAndNavigate($event)"
                  @view-appliances="activeTab = 'machines'"
                />
              </div>
            </div>
          </div>

          <!-- TAB 2: APPLIANCES HUB VIEW -->
          <div v-else-if="activeTab === 'machines'" class="space-y-6 animate-fadeIn">
            <!-- Filter Bar -->
            <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h3 class="text-lg font-bold text-slate-900 dark:text-white tracking-tight">
                  All Available & In-Use Units
                </h3>
                <p class="text-xs sm:text-sm text-slate-600 dark:text-slate-400 mt-0.5">
                  Claim free units or send polite peer buzzes for finished loads
                </p>
              </div>

              <!-- Filter Pills -->
              <div class="flex items-center gap-1.5 overflow-x-auto pb-1">
                <button
                  v-for="f in filterTabs"
                  :key="f.id"
                  @click="filterType = f.id"
                  :class="[
                    'px-4 py-2 rounded-full text-xs font-bold transition-all whitespace-nowrap',
                    filterType === f.id
                      ? 'bg-slate-900 text-white dark:bg-white dark:text-slate-900 shadow-xs'
                      : darkMode
                      ? 'bg-slate-800 text-slate-600 hover:text-white'
                      : 'bg-white border border-slate-200 text-slate-600 hover:text-slate-900 hover:bg-slate-50 shadow-2xs'
                  ]"
                >
                  {{ f.label }}
                </button>
              </div>
            </div>

            <!-- 5. 6-Machine Appliances Grid -->
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-5">
              <ApplianceCard
                v-for="machine in filteredMachines"
                :key="machine.id"
                :machine="machine"
                :is-my-machine="myMachine.claimed && myMachine.id === machine.id"
                :dark-mode="darkMode"
                @select="openMachineDetail"
                @claim="handleClaimMachine"
                @buzz="handleSendBuzz"
              />
            </div>
          </div>

          <!-- TAB 3: RESIDENT PROFILE VIEW -->
          <div v-else-if="activeTab === 'profile'">
            <!-- 6. Resident Profile Component -->
            <ResidentProfileView
              :my-machine="myMachine"
              :dark-mode="darkMode"
            />
          </div>

        </div>
      </main>
    </div>

    <!-- 7. MOBILE BOTTOM FLOATING DOCK -->
    <MobileBottomNav
      :active-tab="activeTab"
      :free-machines-count="freeMachinesCount"
      :dark-mode="darkMode"
      @update:active-tab="activeTab = $event"
    />

    <!-- 8. SETTINGS POPUP MODAL -->
    <SettingsModal
      :show-settings="showSettings"
      :dark-mode="darkMode"
      :push-alert-enabled="pushAlertEnabled"
      :anonymous-buzz-enabled="anonymousBuzzEnabled"
      @close="showSettings = false"
      @set-theme="setTheme($event)"
      @update:push-alert-enabled="pushAlertEnabled = $event; showToast(pushAlertEnabled ? 'Alerts enabled' : 'Alerts disabled')"
      @update:anonymous-buzz-enabled="anonymousBuzzEnabled = $event"
    />

    <!-- 9. RESIDENT MACHINE STATUS & WAITLIST DRAWER/MODAL -->
    <MachineStatusModal
      :is-open="isDetailModalOpen"
      :machine="selectedMachineForDetail"
      :is-my-machine="myMachine.claimed && myMachine.id === selectedMachineForDetail?.id"
      :dark-mode="darkMode"
      :current-user="getCurrentUser()"
      @close="isDetailModalOpen = false"
      @claim="handleClaimMachine"
      @buzz="handleSendBuzz"
      @release="handleReleaseMachine"
      @join-queue="handleJoinQueue"
      @leave-queue="handleLeaveQueue"
    />
  </div>
</template>

<style scoped>
@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(4px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.animate-fadeIn {
  animation: fadeIn 0.25s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}

.tabular-nums {
  font-variant-numeric: tabular-nums;
}
</style>
