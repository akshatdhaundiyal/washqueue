<script setup>
import {
  Lock
} from 'lucide-vue-next'

const props = defineProps({
  isWsConnected: {
    type: Boolean,
    default: false
  },
  darkMode: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['lock-session'])
</script>

<template>
  <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
    <!-- WebSocket Health Card -->
    <div class="rounded-3xl p-5 border space-y-2" :class="darkMode ? 'bg-[#121824] border-white/10' : 'bg-white border-slate-200 shadow-xs'">
      <span class="text-xs font-mono font-bold uppercase block" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">WebSocket Status</span>
      <div class="flex items-center gap-2">
        <span class="w-2.5 h-2.5 rounded-full" :class="isWsConnected ? 'bg-emerald-500' : 'bg-rose-500'"></span>
        <span class="font-mono font-bold text-sm" :class="darkMode ? 'text-white' : 'text-slate-900'">
          {{ isWsConnected ? 'Active (<10ms Push)' : 'Disconnected (Using 1s Poll)' }}
        </span>
      </div>
      <p class="text-[11px] font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
        Persistent socket broadcasts state changes directly to browsers with zero request lag.
      </p>
    </div>

    <!-- Cloud Sync Health Card -->
    <div class="rounded-3xl p-5 border space-y-2" :class="darkMode ? 'bg-[#121824] border-white/10' : 'bg-white border-slate-200 shadow-xs'">
      <span class="text-xs font-mono font-bold uppercase block" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">Cloud Sync & Buffer</span>
      <div class="flex items-center gap-2">
        <span class="w-2.5 h-2.5 rounded-full bg-emerald-500"></span>
        <span class="font-mono font-bold text-sm" :class="darkMode ? 'text-white' : 'text-slate-900'">
          Supabase Sync Ready
        </span>
      </div>
      <p class="text-[11px] font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
        Offline buffer replays state changes automatically if hostel Wi-Fi connection drops.
      </p>
    </div>

    <!-- Session Lock Card -->
    <div class="rounded-3xl p-5 border space-y-2 flex flex-col justify-between" :class="darkMode ? 'bg-[#121824] border-white/10' : 'bg-white border-slate-200 shadow-xs'">
      <div>
        <span class="text-xs font-mono font-bold uppercase block" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">Operator Session</span>
        <span class="font-mono font-bold text-sm text-emerald-500 block">Authenticated</span>
        <p class="text-[11px] font-mono mt-1" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
          PIN is stored in temporary session storage. Click below to lock this terminal immediately.
        </p>
      </div>
      <button 
        @click="emit('lock-session')"
        class="w-full py-2 bg-rose-500/10 border border-rose-500/30 text-rose-500 hover:bg-rose-500/20 text-xs font-mono font-bold rounded-xl transition active:scale-95 flex items-center justify-center gap-1.5 mt-3 cursor-pointer"
      >
        <Lock class="w-3.5 h-3.5" />
        <span>Lock Admin Session</span>
      </button>
    </div>
  </div>
</template>
