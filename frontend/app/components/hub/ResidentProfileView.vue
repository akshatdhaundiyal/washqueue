<script setup>
import { ref, onMounted } from 'vue'
import { Info } from 'lucide-vue-next'

const { hostelName } = useHostelBranding()

const studentUser = ref(null)

onMounted(() => {
  if (typeof localStorage !== 'undefined') {
    try {
      const raw = localStorage.getItem('washqueue_student_user')
      studentUser.value = raw ? JSON.parse(raw) : null
    } catch (e) {}
  }
})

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
</script>

<template>
  <div class="space-y-6 animate-fadeIn max-w-2xl">
    <!-- Profile Card -->
    <div
      :class="[
        'p-8 rounded-[28px] border text-center',
        darkMode ? 'bg-[#151921] border-slate-800' : 'bg-white border-slate-200/80 shadow-xs'
      ]"
    >
      <div
        class="w-20 h-20 rounded-full mx-auto flex items-center justify-center font-bold text-xl uppercase ring-4 ring-slate-100 dark:ring-slate-700/80 mb-3"
        :class="darkMode ? 'bg-sky-950 text-sky-400' : 'bg-sky-100 text-sky-700'"
      >
        {{ (studentUser?.name || 'R').slice(0, 2) }}
      </div>
      <h3 class="font-black text-2xl text-slate-900 dark:text-white">
        {{ studentUser?.name || 'Resident' }}
      </h3>
      <p class="text-xs sm:text-sm text-slate-600 dark:text-slate-400 font-medium mt-0.5">
        {{ studentUser?.room_number ? `Room ${studentUser.room_number}` : 'Registered Resident' }} • {{ studentUser?.hostel || hostelName }}
      </p>

      <div class="grid grid-cols-2 gap-3 mt-6">
        <div :class="['p-4 rounded-2xl border', darkMode ? 'bg-slate-800/40 border-slate-700' : 'bg-slate-50 border-slate-200/80']">
          <span class="text-xs text-slate-600 dark:text-slate-400 block font-medium">My machine</span>
          <span class="text-base font-bold text-slate-900 dark:text-white mt-0.5 block">
            {{ myMachine.claimed ? myMachine.name : 'None' }}
          </span>
        </div>
        <div :class="['p-4 rounded-2xl border', darkMode ? 'bg-slate-800/40 border-slate-700' : 'bg-slate-50 border-slate-200/80']">
          <span class="text-xs text-slate-600 dark:text-slate-400 block font-medium">Status</span>
          <span class="text-base font-bold text-slate-900 dark:text-white mt-0.5 block">{{ myMachine.claimed ? myMachine.cycleStage : 'No active booking' }}</span>
        </div>
      </div>
    </div>

    <!-- Protocol Rules -->
    <div
      :class="[
        'p-6 sm:p-7 rounded-[28px] border space-y-3 text-xs sm:text-sm',
        darkMode ? 'bg-[#151921] border-slate-800 text-slate-300' : 'bg-white border-slate-200/80 text-slate-600 shadow-xs'
      ]"
    >
      <div class="font-bold text-slate-900 dark:text-white flex items-center gap-2 text-base">
        <Info class="w-4 h-4 text-sky-700 dark:text-sky-400" />
        <span>Hostel Laundry Protocol</span>
      </div>
      <p class="leading-relaxed font-normal">
        1. Please unload your clothes within 15 minutes of motor power shutdown (0W draw).
      </p>
      <p class="leading-relaxed font-normal">
        2. If uncollected after cycle completion, other residents may place laundry into the designated clean baskets.
      </p>
      <p class="leading-relaxed font-normal">
        3. Use the inline "Buzz to Empty" button on the Appliances screen before touching unattended clothes.
      </p>
    </div>
  </div>
</template>
