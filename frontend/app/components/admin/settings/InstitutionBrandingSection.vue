<script setup>
import { ref } from 'vue'
import {
  School,
  Building2,
  Upload,
  Image as ImageIcon,
  RotateCcw,
  Check
} from 'lucide-vue-next'
import AppBranding from '~/components/common/AppBranding.vue'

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

const {
  institutionName,
  institutionShort,
  institutionLogo,
  hostelName,
  hostelLogo,
  hubLocation,
  syncBrandingToBackend,
  resetDefaults
} = useHostelBranding()

const showSavedFeedback = ref(false)
let saveFeedbackTimer = null

const triggerSavedNotice = () => {
  if (saveFeedbackTimer) clearTimeout(saveFeedbackTimer)
  showSavedFeedback.value = true
  syncBrandingToBackend(props.adminPin)
  saveFeedbackTimer = setTimeout(() => {
    showSavedFeedback.value = false
  }, 2500)
}

const handleOrgLogoUpload = (e) => {
  const file = e.target.files?.[0]
  if (!file) return
  const reader = new FileReader()
  reader.onload = (event) => {
    institutionLogo.value = event.target?.result || ''
    triggerSavedNotice()
  }
  reader.readAsDataURL(file)
}

const handleHostelLogoUpload = (e) => {
  const file = e.target.files?.[0]
  if (!file) return
  const reader = new FileReader()
  reader.onload = (event) => {
    hostelLogo.value = event.target?.result || ''
    triggerSavedNotice()
  }
  reader.readAsDataURL(file)
}

const clearOrgLogo = () => {
  institutionLogo.value = ''
  triggerSavedNotice()
}

const clearHostelLogo = () => {
  hostelLogo.value = ''
  triggerSavedNotice()
}

const handleResetDefaults = () => {
  resetDefaults()
  triggerSavedNotice()
}
</script>

<template>
  <div
    :class="[
      'rounded-3xl p-6 border space-y-6 transition-all',
      darkMode ? 'bg-[#121824] border-white/10' : 'bg-white border-slate-200 shadow-xs'
    ]"
  >
    <!-- Header -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b pb-4" :class="darkMode ? 'border-white/10' : 'border-slate-100'">
      <div class="flex items-center gap-3">
        <div class="w-10 h-10 rounded-2xl bg-gradient-to-tr from-sky-500 to-indigo-600 flex items-center justify-center text-white shadow-sm">
          <School class="w-5 h-5" />
        </div>
        <div>
          <h3 class="text-sm font-bold" :class="darkMode ? 'text-white' : 'text-slate-900'">
            Institution and hostel branding
          </h3>
          <p class="text-[11px] font-mono" :class="darkMode ? 'text-slate-400' : 'text-slate-500'">
            Customize organization name/logo and hostel hall name/logo across all resident and admin interfaces.
          </p>
        </div>
      </div>

      <div class="flex items-center gap-2">
        <transition name="fade">
          <span
            v-if="showSavedFeedback"
            class="px-3 py-1 rounded-full text-[11px] font-mono font-bold bg-emerald-500/15 text-emerald-500 border border-emerald-500/30 flex items-center gap-1.5"
          >
            <Check class="w-3.5 h-3.5" /> Saved Live ✓
          </span>
        </transition>

        <button
          @click="handleResetDefaults"
          class="px-3.5 py-1.5 border font-mono font-bold text-xs rounded-xl transition flex items-center gap-1.5 active:scale-95 cursor-pointer"
          :class="darkMode ? 'border-white/10 text-slate-400 hover:text-white hover:bg-slate-800' : 'border-slate-200 text-slate-600 hover:text-slate-900 hover:bg-slate-100'"
          title="Reset to default institution & hostel names"
        >
          <RotateCcw class="w-3 h-3" />
          <span>Reset</span>
        </button>
      </div>
    </div>

    <!-- Two-Column Grid: Organization vs Hostel -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <!-- Column A: Organization / University -->
      <div class="space-y-4 p-5 rounded-2xl border" :class="darkMode ? 'bg-[#0a0e17] border-white/10' : 'bg-slate-50 border-slate-200/80'">
        <div class="flex items-center gap-2">
          <Building2 class="w-4 h-4 text-sky-500" />
          <span class="text-xs font-mono font-bold uppercase tracking-wider text-slate-800 dark:text-slate-200">
            Organization / University
          </span>
        </div>

        <!-- Org Name -->
        <div>
          <label class="text-[11px] font-mono font-bold block mb-1.5" :class="darkMode ? 'text-slate-300' : 'text-slate-700'" for="institutionbrandingsection-f1">
            Organization Name
          </label>
          <input id="institutionbrandingsection-f1"
            v-model="institutionName"
            @change="triggerSavedNotice"
            type="text"
            placeholder="e.g. Master's Union University"
            class="w-full px-3.5 py-2.5 rounded-xl border text-xs font-mono focus:outline-none focus:border-sky-500 transition"
            :class="darkMode ? 'bg-[#121824] border-white/10 text-white placeholder-zinc-600' : 'bg-white border-slate-300 text-slate-900 placeholder-slate-400'"
          />
        </div>

        <!-- Org Short Name -->
        <div>
          <label class="text-[11px] font-mono font-bold block mb-1.5" :class="darkMode ? 'text-slate-300' : 'text-slate-700'" for="institutionbrandingsection-f2">
            Short Code / Abbreviation
          </label>
          <input id="institutionbrandingsection-f2"
            v-model="institutionShort"
            @change="triggerSavedNotice"
            type="text"
            placeholder="e.g. Masters Union"
            class="w-full px-3.5 py-2.5 rounded-xl border text-xs font-mono focus:outline-none focus:border-sky-500 transition"
            :class="darkMode ? 'bg-[#121824] border-white/10 text-white placeholder-zinc-600' : 'bg-white border-slate-300 text-slate-900 placeholder-slate-400'"
          />
        </div>

        <!-- Org Logo Upload -->
        <div>
          <label class="text-[11px] font-mono font-bold block mb-1.5" :class="darkMode ? 'text-slate-300' : 'text-slate-700'">
            Organization Logo (Square Icon)
          </label>
          <div class="flex items-center gap-3">
            <div
              class="w-12 h-12 rounded-xl border flex items-center justify-center overflow-hidden shrink-0"
              :class="darkMode ? 'bg-[#121824] border-white/10 text-slate-400' : 'bg-white border-slate-200 text-slate-500 shadow-2xs'"
            >
              <img
                v-if="institutionLogo"
                :src="institutionLogo"
                alt="Org Logo"
                class="w-full h-full object-cover"
              />
              <ImageIcon v-else class="w-5 h-5" />
            </div>

            <div class="flex flex-wrap items-center gap-2">
              <label
                class="px-3 py-1.5 rounded-xl border text-xs font-mono font-bold cursor-pointer transition flex items-center gap-1.5 active:scale-95"
                :class="darkMode ? 'bg-slate-800 border-slate-700 text-slate-200 hover:text-white' : 'bg-white border-slate-300 text-slate-700 hover:bg-slate-100'"
              >
                <Upload class="w-3.5 h-3.5" />
                <span>Upload Logo</span>
                <input
                  type="file"
                  accept="image/*"
                  class="hidden"
                  @change="handleOrgLogoUpload"
                />
              </label>

              <button
                v-if="institutionLogo"
                @click="clearOrgLogo"
                class="px-3 py-1.5 rounded-xl border text-xs font-mono font-bold text-rose-500 hover:bg-rose-500/10 transition cursor-pointer"
                :class="darkMode ? 'border-rose-500/30' : 'border-rose-200'"
              >
                Remove
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- Column B: Hostel / Residence Hall -->
      <div class="space-y-4 p-5 rounded-2xl border" :class="darkMode ? 'bg-[#0a0e17] border-white/10' : 'bg-slate-50 border-slate-200/80'">
        <div class="flex items-center gap-2">
          <School class="w-4 h-4 text-emerald-500" />
          <span class="text-xs font-mono font-bold uppercase tracking-wider text-slate-800 dark:text-slate-200">
            Hostel / Residence Hall
          </span>
        </div>

        <!-- Hostel Name -->
        <div>
          <label class="text-[11px] font-mono font-bold block mb-1.5" :class="darkMode ? 'text-slate-300' : 'text-slate-700'" for="institutionbrandingsection-f3">
            Residence Hall / Hostel Name
          </label>
          <input id="institutionbrandingsection-f3"
            v-model="hostelName"
            @change="triggerSavedNotice"
            type="text"
            placeholder="e.g. Block B • Aryabhatta Hall"
            class="w-full px-3.5 py-2.5 rounded-xl border text-xs font-mono focus:outline-none focus:border-emerald-500 transition"
            :class="darkMode ? 'bg-[#121824] border-white/10 text-white placeholder-zinc-600' : 'bg-white border-slate-300 text-slate-900 placeholder-slate-400'"
          />
        </div>

        <!-- Hub Location -->
        <div>
          <label class="text-[11px] font-mono font-bold block mb-1.5" :class="darkMode ? 'text-slate-300' : 'text-slate-700'" for="institutionbrandingsection-f4">
            Laundry Room Location Note
          </label>
          <input id="institutionbrandingsection-f4"
            v-model="hubLocation"
            @change="triggerSavedNotice"
            type="text"
            placeholder="e.g. Basement Laundry Room"
            class="w-full px-3.5 py-2.5 rounded-xl border text-xs font-mono focus:outline-none focus:border-emerald-500 transition"
            :class="darkMode ? 'bg-[#121824] border-white/10 text-white placeholder-zinc-600' : 'bg-white border-slate-300 text-slate-900 placeholder-slate-400'"
          />
        </div>

        <!-- Hostel Logo Upload -->
        <div>
          <label class="text-[11px] font-mono font-bold block mb-1.5" :class="darkMode ? 'text-slate-300' : 'text-slate-700'">
            Hostel Emblem / Crest (Optional)
          </label>
          <div class="flex items-center gap-3">
            <div
              class="w-12 h-12 rounded-xl border flex items-center justify-center overflow-hidden shrink-0"
              :class="darkMode ? 'bg-[#121824] border-white/10 text-slate-400' : 'bg-white border-slate-200 text-slate-500 shadow-2xs'"
            >
              <img
                v-if="hostelLogo"
                :src="hostelLogo"
                alt="Hostel Logo"
                class="w-full h-full object-cover"
              />
              <School v-else class="w-5 h-5 text-emerald-500" />
            </div>

            <div class="flex flex-wrap items-center gap-2">
              <label
                class="px-3 py-1.5 rounded-xl border text-xs font-mono font-bold cursor-pointer transition flex items-center gap-1.5 active:scale-95"
                :class="darkMode ? 'bg-slate-800 border-slate-700 text-slate-200 hover:text-white' : 'bg-white border-slate-300 text-slate-700 hover:bg-slate-100'"
              >
                <Upload class="w-3.5 h-3.5" />
                <span>Upload Emblem</span>
                <input
                  type="file"
                  accept="image/*"
                  class="hidden"
                  @change="handleHostelLogoUpload"
                />
              </label>

              <button
                v-if="hostelLogo"
                @click="clearHostelLogo"
                class="px-3 py-1.5 rounded-xl border text-xs font-mono font-bold text-rose-500 hover:bg-rose-500/10 transition cursor-pointer"
                :class="darkMode ? 'border-rose-500/30' : 'border-rose-200'"
              >
                Remove
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Live Branding Preview Strip -->
    <div
      class="p-4 rounded-2xl border flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3"
      :class="darkMode ? 'bg-[#0a0e17] border-white/10' : 'bg-slate-100/70 border-slate-200'"
    >
      <div class="space-y-1">
        <span class="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400 block">
          Live header preview
        </span>
        <p class="text-[11px] font-mono text-slate-500 dark:text-slate-400">
          This is how your students and hostel staff see your branding in the top navigation bar.
        </p>
      </div>

      <div
        class="p-3 rounded-xl border shadow-xs"
        :class="darkMode ? 'bg-[#121824] border-white/10' : 'bg-white border-slate-200'"
      >
        <AppBranding
          :compact="false"
          :dark-mode="darkMode"
          logo-mode="icon"
        />
      </div>
    </div>
  </div>
</template>
