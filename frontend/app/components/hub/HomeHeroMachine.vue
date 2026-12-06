<script setup>
import { Disc, Power, Bell, Sparkles } from 'lucide-vue-next'

const props = defineProps({
  myMachine: {
    type: Object,
    required: true
  },
  darkMode: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['release-machine', 'browse-machines', 'toggle-notify', 'view-details'])
</script>

<template>
  <div
    :class="[
      'rounded-[28px] sm:rounded-[32px] p-6 sm:p-8 border relative overflow-hidden transition-all',
      darkMode
        ? 'bg-gradient-to-br from-slate-900 via-[#141822] to-slate-900 border-slate-800 shadow-xl'
        : 'bg-white border-slate-200/80 shadow-[0_4px_20px_rgba(0,0,0,0.03)]'
    ]"
  >
    <!-- State A: When Machine is Claimed -->
    <div v-if="myMachine.claimed">
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-2.5">
          <span class="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-ping" />
          <span class="text-sm font-bold text-slate-900 dark:text-white tracking-tight">
            {{ myMachine.name }}
          </span>
          <button
            @click="emit('view-details')"
            class="text-xs font-bold px-2.5 py-0.5 rounded-md bg-sky-500/15 text-sky-700 dark:text-sky-400 border border-sky-500/30 hover:bg-sky-500/25 transition-all flex items-center gap-1 cursor-pointer"
            title="View Machine Status Drawer"
          >
            <span>{{ myMachine.cycleStage || 'In use' }}</span>
            <span class="text-xs opacity-70">▸</span>
          </button>
        </div>
        <button
          @click="emit('release-machine')"
          :class="[
            'text-xs font-bold px-3.5 py-1.5 rounded-full border transition-all hover:scale-105',
            darkMode
              ? 'bg-slate-800 border-slate-700 text-slate-300 hover:text-white'
              : 'bg-slate-100 border-slate-200 text-slate-700 hover:bg-slate-200 hover:text-slate-900'
          ]"
        >
          Release Load
        </button>
      </div>

      <!-- Active Stopwatch Display (JetBrains Mono tabular numbers) -->
      <div class="my-7 sm:my-9">
        <span class="text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-400 block mb-1">
          {{ myMachine.isOn ? 'Active Elapsed Time' : 'Reserved Slot • Start Grace Period' }}
        </span>
        <div class="flex items-baseline gap-2.5">
          <span class="text-6xl sm:text-7xl font-black tracking-tight font-mono text-slate-900 dark:text-white tabular-nums">
            {{ myMachine.isOn ? myMachine.runningMinutes : Math.max(0, 15 - (myMachine.runningMinutes || 0)) }}
          </span>
          <span class="text-xl sm:text-2xl font-bold text-slate-600 dark:text-slate-400">
            {{ myMachine.isOn ? 'min running' : 'min left to start' }}
          </span>
        </div>
        <p class="text-xs sm:text-sm text-slate-600 dark:text-slate-400 mt-2 font-normal flex items-center justify-between flex-wrap gap-2">
          <span>Started at <strong class="font-medium text-slate-700 dark:text-slate-200">{{ myMachine.startedAt }}</strong></span>
          <span v-if="myMachine.isOn && myMachine.remainingMinutes != null" class="font-mono font-bold text-emerald-700 dark:text-emerald-400">{{ myMachine.remainingMinutes > 0 ? `About ${myMachine.remainingMinutes} min left (estimate)` : 'Taking longer than a usual cycle' }}</span>
          <span v-else-if="!myMachine.isOn && myMachine.hasPlug !== false" class="font-bold text-amber-700 dark:text-amber-400">Power is on • load your clothes</span>
          <span v-else-if="!myMachine.isOn" class="font-bold text-amber-700 dark:text-amber-400">Load your clothes and start the {{ myMachine.type === 'dryer' ? 'dryer' : 'machine' }}</span>
        </p>
      </div>

      <!-- Status Capsule & Completion Notification Alert -->
      <div class="pt-5 border-t border-slate-100 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div class="inline-flex items-center gap-2 bg-slate-900 dark:bg-slate-800 text-white px-4 py-2 rounded-full text-xs font-bold self-start sm:self-auto shadow-xs">
          <Power class="w-3.5 h-3.5" :class="myMachine.isOn ? 'text-emerald-400' : 'text-amber-400'" />
          <span>{{ myMachine.isCompleted ? 'Cycle finished • Uncollected' : (myMachine.isOn ? 'Running' : (myMachine.hasPlug === false ? 'Booked • start the ' + (myMachine.type === 'dryer' ? 'dryer' : 'machine') : 'Power on • press start on the ' + (myMachine.type === 'dryer' ? 'dryer' : 'machine'))) }}</span>
        </div>

        <button
          @click="emit('toggle-notify')"
          class="text-xs font-bold text-sky-700 dark:text-sky-400 hover:text-sky-700 dark:hover:text-sky-300 hover:underline flex items-center gap-1.5"
        >
          <Bell class="w-4 h-4" />
          <span>Notify when Cycle Completes</span>
        </button>
      </div>
    </div>

    <!-- State B: When No Machine Claimed -->
    <div v-else class="py-10 text-center space-y-4">
      <div class="w-14 h-14 rounded-full bg-slate-100 dark:bg-slate-800 mx-auto flex items-center justify-center text-slate-600">
        <Disc class="w-7 h-7" />
      </div>
      <div>
        <h4 class="font-bold text-base text-slate-900 dark:text-white">No Machine Claimed</h4>
        <p class="text-xs sm:text-sm text-slate-600 dark:text-slate-400 mt-1 max-w-[280px] mx-auto">
          Check available machines in the Appliances tab to claim one before washing.
        </p>
      </div>
      <button
        @click="emit('browse-machines')"
        class="py-3 px-6 rounded-full text-xs sm:text-sm font-bold bg-slate-900 text-white dark:bg-white dark:text-slate-900 shadow-md hover:scale-105 transition-all"
      >
        Browse & Claim Machine
      </button>
    </div>
  </div>
</template>
