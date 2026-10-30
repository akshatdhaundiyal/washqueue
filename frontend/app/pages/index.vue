<script setup>
import { ref, onMounted } from 'vue'
import {
  Sparkles,
  Waves,
  ArrowRight,
  CheckCircle2,
  Clock,
  ShieldCheck,
  BellRing,
  LogIn,
  Sun,
  Moon,
  HelpCircle,
  Users,
  Smartphone,
  Check,
  ChevronDown,
  CalendarClock,
  Sparkle,
  Hourglass,
  Layers,
  HeartHandshake
} from 'lucide-vue-next'
import AppLogo from '~/components/common/AppLogo.vue'

// SEO Meta
useHead({
  title: 'WashQueue — Smart Campus Hostel Laundry Platform',
  meta: [
    {
      name: 'description',
      content: 'WashQueue is the modern smart laundry management platform for university hostels and student residence halls. Check availability from your room, get completion alerts, and eliminate laundry day stress.'
    }
  ]
})

// Hostel Branding
const {
  institutionName,
  hostelName,
  fetchBranding
} = useHostelBranding()

// Persistent App Theme (Dark/Light)
const { isDark: darkMode, toggleTheme } = useAppTheme()

// Localized Timezone
const { formatTime } = useAppTimezone()

// Current Live Time Display
const currentTimeString = ref('')
let timeInterval = null

const updateClock = () => {
  currentTimeString.value = formatTime(new Date(), { includeSeconds: true })
}

// FAQ Accordion State
const activeFaqIndex = ref(null)
const toggleFaq = (idx) => {
  activeFaqIndex.value = activeFaqIndex.value === idx ? null : idx
}

onMounted(async () => {
  updateClock()
  timeInterval = setInterval(updateClock, 1000)
  await fetchBranding()
})

// FAQ Items Data (Product & Project focused)
const faqs = [
  {
    q: 'What is WashQueue?',
    a: 'WashQueue is an intelligent laundry management platform designed specifically for college hostels and university residence halls. It lets residents check machine availability from their rooms, receive instant notifications when their cycle finishes, and coordinate smooth machine turnover without awkward hallway confrontations.'
  },
  {
    q: 'Do I need to download an app from the App Store or Play Store?',
    a: 'No download is required! WashQueue is a lightweight, high-performance web application that runs seamlessly in any modern browser on your iPhone, Android phone, iPad, or laptop.'
  },
  {
    q: 'Can I check machine availability without logging in?',
    a: 'Yes! Any campus resident or guest can open the Laundry Hub to view free washers and dryers in their hostel block. You only need to sign in when you want to claim a machine, join a digital queue, or receive mobile alerts.'
  },
  {
    q: 'How does WashQueue prevent laundry bottlenecks?',
    a: 'When a laundry cycle concludes, the platform immediately alerts the resident to collect their clothes. If laundry remains uncollected after a grace period, waiting peers can send courteous, anonymous collection reminders to keep appliances moving.'
  },
  {
    q: 'How is student privacy protected?',
    a: 'Student personal data is strictly protected. Only your verified room number is displayed on active loads so peers know which basket belongs to whom. Your name, phone number, and email are never shared publicly.'
  }
]
</script>

<template>
  <div :class="['min-h-screen transition-colors duration-200 selection:bg-sky-500/20', darkMode ? 'bg-[#0a0c10] text-slate-100' : 'bg-[#f8fafc] text-slate-900']">
    <!-- ======================================================================= -->
    <!-- 1. STICKY TOP NAVBAR                                                    -->
    <!-- ======================================================================= -->
    <header
      :class="[
        'sticky top-0 z-40 w-full border-b transition-colors duration-200 backdrop-blur-xl',
        darkMode ? 'bg-[#0a0c10]/85 border-slate-800/80' : 'bg-white/85 border-slate-200/80'
      ]"
    >
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 sm:h-20 flex items-center justify-between gap-4">
        <!-- Logo & Branding -->
        <NuxtLink to="/" class="flex items-center gap-3 group">
          <AppLogo mode="full" :dark-mode="darkMode" size-class="h-8 sm:h-10" />
        </NuxtLink>

        <!-- Center Nav Anchors (Product Focused) -->
        <nav class="hidden md:flex items-center gap-7 text-xs font-bold tracking-wide text-slate-600 dark:text-slate-400">
          <a href="#product" class="hover:text-sky-600 dark:hover:text-sky-400 transition">
            Overview
          </a>
          <a href="#features" class="hover:text-sky-600 dark:hover:text-sky-400 transition">
            Features
          </a>
          <a href="#how-it-works" class="hover:text-sky-600 dark:hover:text-sky-400 transition">
            How It Works
          </a>
          <a href="#community" class="hover:text-sky-600 dark:hover:text-sky-400 transition">
            Campus Living
          </a>
          <a href="#faq" class="hover:text-sky-600 dark:hover:text-sky-400 transition">
            FAQ
          </a>
        </nav>

        <!-- Right Controls (Theme Toggle + Laundry Hub + Single Login) -->
        <div class="flex items-center gap-2.5 sm:gap-3">
          <!-- Theme Switcher -->
          <button
            @click="toggleTheme"
            :class="[
              'p-2 rounded-xl border transition-all cursor-pointer',
              darkMode
                ? 'bg-slate-900 border-slate-800 text-amber-400 hover:text-amber-300 hover:border-slate-700'
                : 'bg-white border-slate-200 text-slate-600 hover:text-slate-900 hover:border-slate-300 shadow-2xs'
            ]"
            :title="darkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'"
            aria-label="Toggle Color Theme"
          >
            <Sun v-if="darkMode" class="w-4 h-4" />
            <Moon v-else class="w-4 h-4 text-slate-600" />
          </button>

          <!-- Laundry Hub Navigation Link -->
          <NuxtLink
            to="/resident"
            :class="[
              'hidden sm:inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold border transition-all',
              darkMode
                ? 'bg-slate-900/60 border-slate-800 text-slate-300 hover:text-white hover:border-slate-700'
                : 'bg-white border-slate-200 text-slate-700 hover:text-slate-900 hover:border-slate-300 shadow-2xs'
            ]"
          >
            <Waves class="w-3.5 h-3.5 text-sky-500" />
            <span>Laundry Hub</span>
          </NuxtLink>

          <!-- 1 Unified Log In Button (Resident or Admin) -->
          <NuxtLink
            to="/login"
            class="relative group inline-flex items-center gap-2 px-4 py-2 sm:py-2.5 rounded-xl text-xs sm:text-sm font-extrabold text-white bg-gradient-to-r from-sky-500 via-sky-600 to-indigo-600 hover:from-sky-400 hover:to-indigo-500 shadow-md shadow-sky-500/20 active:scale-95 transition-all cursor-pointer"
            title="Log In as Resident or Admin"
          >
            <LogIn class="w-3.5 h-3.5" />
            <span>Log In</span>
          </NuxtLink>
        </div>
      </div>
    </header>

    <!-- ======================================================================= -->
    <!-- 2. HERO SECTION                                                         -->
    <!-- ======================================================================= -->
    <section class="relative pt-14 sm:pt-24 pb-16 sm:pb-24 overflow-hidden">
      <!-- Ambient Glow Backdrop -->
      <div class="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] sm:w-[900px] h-[350px] bg-gradient-to-tr from-sky-500/15 via-indigo-500/10 to-teal-400/15 blur-[120px] rounded-full pointer-events-none -z-10" />

      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div class="text-center max-w-3xl mx-auto space-y-6 sm:space-y-8">
          <!-- Project Category Pill -->
          <div
            class="inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-xs font-bold border transition-all shadow-2xs"
            :class="darkMode ? 'bg-sky-950/40 border-sky-800/60 text-sky-300' : 'bg-sky-50 border-sky-200 text-sky-700'"
          >
            <Sparkles class="w-3.5 h-3.5 text-sky-500" />
            <span>Smart Campus Living • {{ institutionName }}</span>
          </div>

          <!-- Headline -->
          <h1 class="text-3xl sm:text-5xl lg:text-6xl font-black tracking-tight leading-[1.12] text-slate-900 dark:text-white">
            Never walk down to an
            <span class="bg-gradient-to-r from-sky-500 via-cyan-400 to-indigo-500 bg-clip-text text-transparent">
              occupied washing machine
            </span>
            again.
          </h1>

          <!-- Subheadline -->
          <p class="text-sm sm:text-lg text-slate-600 dark:text-slate-300 max-w-2xl mx-auto font-medium leading-relaxed">
            WashQueue is the smart laundry management system built for hostel residence halls. Check machine availability from your room, receive instant completion alerts, and enjoy hassle-free laundry days.
          </p>

          <!-- Main Actions -->
          <div class="flex flex-col sm:flex-row items-center justify-center gap-3.5 pt-2">
            <NuxtLink
              to="/resident"
              class="w-full sm:w-auto inline-flex items-center justify-center gap-2.5 px-6 py-3.5 rounded-2xl text-sm font-extrabold text-white bg-sky-600 hover:bg-sky-500 dark:bg-sky-500 dark:hover:bg-sky-400 shadow-lg shadow-sky-500/25 active:scale-95 transition-all"
            >
              <Waves class="w-4 h-4" />
              <span>Explore Laundry Hub</span>
              <ArrowRight class="w-4 h-4" />
            </NuxtLink>

            <a
              href="#product"
              :class="[
                'w-full sm:w-auto inline-flex items-center justify-center gap-2 px-6 py-3.5 rounded-2xl text-sm font-bold border transition-all active:scale-95',
                darkMode
                  ? 'bg-slate-900 border-slate-700/80 text-slate-200 hover:bg-slate-800'
                  : 'bg-white border-slate-300 text-slate-800 hover:bg-slate-50 shadow-2xs'
              ]"
            >
              <span>Learn How It Works ↓</span>
            </a>
          </div>

          <!-- 3 Value Proposition Cards (Product Benefits) -->
          <div
            :class="[
              'grid grid-cols-1 sm:grid-cols-3 gap-4 p-4 sm:p-5 rounded-3xl border text-left mt-10 transition-colors',
              darkMode ? 'bg-slate-900/50 border-slate-800/80 backdrop-blur-md' : 'bg-white/80 border-slate-200/80 backdrop-blur-md shadow-xs'
            ]"
          >
            <!-- Benefit 1 -->
            <div class="p-3">
              <div class="w-8 h-8 rounded-xl bg-sky-500/10 text-sky-600 dark:text-sky-400 flex items-center justify-center mb-2.5">
                <Clock class="w-4 h-4" />
              </div>
              <h4 class="text-sm font-bold text-slate-900 dark:text-white">Save Hours Weekly</h4>
              <p class="text-xs text-slate-500 dark:text-slate-400 mt-1 leading-relaxed">
                Check free machines from your bed. No more hauling heavy baskets downstairs in vain.
              </p>
            </div>

            <!-- Benefit 2 -->
            <div class="p-3 sm:border-l border-slate-200/60 dark:border-slate-800">
              <div class="w-8 h-8 rounded-xl bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 flex items-center justify-center mb-2.5">
                <BellRing class="w-4 h-4" />
              </div>
              <h4 class="text-sm font-bold text-slate-900 dark:text-white">Instant Completion Alerts</h4>
              <p class="text-xs text-slate-500 dark:text-slate-400 mt-1 leading-relaxed">
                Get buzzed the second your wash cycle finishes so you can retrieve clothes promptly.
              </p>
            </div>

            <!-- Benefit 3 -->
            <div class="p-3 sm:border-l border-slate-200/60 dark:border-slate-800">
              <div class="w-8 h-8 rounded-xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 flex items-center justify-center mb-2.5">
                <HeartHandshake class="w-4 h-4" />
              </div>
              <h4 class="text-sm font-bold text-slate-900 dark:text-white">Respectful Peer Nudges</h4>
              <p class="text-xs text-slate-500 dark:text-slate-400 mt-1 leading-relaxed">
                Anonymous reminders keep laundry moving smoothly with zero awkward hallway friction.
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ======================================================================= -->
    <!-- 3. PRODUCT OVERVIEW & PROBLEM SOLVED                                    -->
    <!-- ======================================================================= -->
    <section id="product" class="py-16 sm:py-24 border-t border-b transition-colors"
      :class="darkMode ? 'bg-[#0e1117] border-slate-800/80' : 'bg-slate-100/50 border-slate-200/80'"
    >
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div class="text-center max-w-2xl mx-auto mb-14 space-y-3">
          <div class="inline-flex items-center gap-1.5 text-xs font-bold text-sky-600 dark:text-sky-400 uppercase tracking-wider">
            <Sparkle class="w-3.5 h-3.5" />
            <span>Why WashQueue</span>
          </div>
          <h2 class="text-2xl sm:text-4xl font-black tracking-tight text-slate-900 dark:text-white">
            Say Goodbye to Hostel Laundry Frustrations
          </h2>
          <p class="text-xs sm:text-sm text-slate-600 dark:text-slate-400">
            College hostels have dozens of residents sharing a handful of washing machines. WashQueue replaces chaotic guesswork with clear, civilized coordination.
          </p>
        </div>

        <!-- Before vs After Comparison Grid -->
        <div class="grid grid-cols-1 md:grid-cols-2 gap-6 lg:gap-8 max-w-4xl mx-auto">
          <!-- The Old Way -->
          <div
            :class="[
              'p-6 sm:p-8 rounded-3xl border transition-all',
              darkMode ? 'bg-rose-950/20 border-rose-900/40 text-slate-200' : 'bg-rose-50/60 border-rose-200 text-slate-800'
            ]"
          >
            <div class="flex items-center gap-2.5 mb-4 text-rose-600 dark:text-rose-400 font-bold text-sm">
              <span class="w-6 h-6 rounded-full bg-rose-500/10 flex items-center justify-center text-xs">✕</span>
              <span>The Typical Hostel Experience</span>
            </div>
            <ul class="space-y-3 text-xs sm:text-sm text-slate-600 dark:text-slate-400">
              <li class="flex items-start gap-2.5">
                <span class="text-rose-500 shrink-0">•</span>
                <span>Walking down multiple floors only to find all washing machines occupied.</span>
              </li>
              <li class="flex items-start gap-2.5">
                <span class="text-rose-500 shrink-0">•</span>
                <span>Clothes sitting wet in drums for hours because owners forgot their timers.</span>
              </li>
              <li class="flex items-start gap-2.5">
                <span class="text-rose-500 shrink-0">•</span>
                <span>Uncomfortable confrontations about whose turn is next in the laundry room.</span>
              </li>
              <li class="flex items-start gap-2.5">
                <span class="text-rose-500 shrink-0">•</span>
                <span>Wasted Sunday mornings waiting around laundry corridors.</span>
              </li>
            </ul>
          </div>

          <!-- The WashQueue Way -->
          <div
            :class="[
              'p-6 sm:p-8 rounded-3xl border transition-all',
              darkMode ? 'bg-emerald-950/20 border-emerald-900/40 text-slate-200' : 'bg-emerald-50/60 border-emerald-200 text-slate-800'
            ]"
          >
            <div class="flex items-center gap-2.5 mb-4 text-emerald-600 dark:text-emerald-400 font-bold text-sm">
              <CheckCircle2 class="w-5 h-5" />
              <span>With WashQueue</span>
            </div>
            <ul class="space-y-3 text-xs sm:text-sm text-slate-600 dark:text-slate-300">
              <li class="flex items-start gap-2.5">
                <span class="text-emerald-500 shrink-0">✓</span>
                <span>Check live machine availability from your bed before lifting your hamper.</span>
              </li>
              <li class="flex items-start gap-2.5">
                <span class="text-emerald-500 shrink-0">✓</span>
                <span>Automated cycle tracking pings your phone the moment your laundry finishes.</span>
              </li>
              <li class="flex items-start gap-2.5">
                <span class="text-emerald-500 shrink-0">✓</span>
                <span>Courteous anonymous nudges encourage fast pickup without awkwardness.</span>
              </li>
              <li class="flex items-start gap-2.5">
                <span class="text-emerald-500 shrink-0">✓</span>
                <span>Transparent digital queues during peak hours ensure fair, first-come rotation.</span>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </section>

    <!-- ======================================================================= -->
    <!-- 4. CORE PRODUCT FEATURES                                                -->
    <!-- ======================================================================= -->
    <section id="features" class="py-16 sm:py-24">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div class="text-center max-w-2xl mx-auto mb-14 space-y-3">
          <div class="inline-flex items-center gap-1.5 text-xs font-bold text-sky-600 dark:text-sky-400 uppercase tracking-wider">
            <Layers class="w-3.5 h-3.5" />
            <span>Product Capabilities</span>
          </div>
          <h2 class="text-2xl sm:text-4xl font-black tracking-tight text-slate-900 dark:text-white">
            Designed for Effortless Campus Laundry
          </h2>
          <p class="text-xs sm:text-sm text-slate-600 dark:text-slate-400">
            Every feature in WashQueue is purpose-built to give hostel residents a smooth, predictable laundry routine.
          </p>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <!-- Feature 1 -->
          <div
            :class="[
              'p-6 sm:p-7 rounded-3xl border transition-all duration-200 hover:-translate-y-1',
              darkMode ? 'bg-slate-900/60 border-slate-800 hover:border-slate-700' : 'bg-white border-slate-200 shadow-xs hover:border-slate-300'
            ]"
          >
            <div class="w-10 h-10 rounded-2xl bg-sky-500/10 text-sky-600 dark:text-sky-400 flex items-center justify-center mb-4">
              <Smartphone class="w-5 h-5" />
            </div>
            <h3 class="text-base font-bold text-slate-900 dark:text-white mb-2">
              Instant Availability Glance
            </h3>
            <p class="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Open the Laundry Hub from any device to see which washers and dryers are free in your block right now.
            </p>
          </div>

          <!-- Feature 2 -->
          <div
            :class="[
              'p-6 sm:p-7 rounded-3xl border transition-all duration-200 hover:-translate-y-1',
              darkMode ? 'bg-slate-900/60 border-slate-800 hover:border-slate-700' : 'bg-white border-slate-200 shadow-xs hover:border-slate-300'
            ]"
          >
            <div class="w-10 h-10 rounded-2xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 flex items-center justify-center mb-4">
              <Clock class="w-5 h-5" />
            </div>
            <h3 class="text-base font-bold text-slate-900 dark:text-white mb-2">
              Automated Cycle Tracking
            </h3>
            <p class="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              No manual kitchen timers needed. The system senses when your cycle is active and calculates realistic remaining duration.
            </p>
          </div>

          <!-- Feature 3 -->
          <div
            :class="[
              'p-6 sm:p-7 rounded-3xl border transition-all duration-200 hover:-translate-y-1',
              darkMode ? 'bg-slate-900/60 border-slate-800 hover:border-slate-700' : 'bg-white border-slate-200 shadow-xs hover:border-slate-300'
            ]"
          >
            <div class="w-10 h-10 rounded-2xl bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 flex items-center justify-center mb-4">
              <BellRing class="w-5 h-5" />
            </div>
            <h3 class="text-base font-bold text-slate-900 dark:text-white mb-2">
              Smart Completion Buzzer
            </h3>
            <p class="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Receive a prompt alert the second your wash cycle finishes so you can collect clean clothes right away.
            </p>
          </div>

          <!-- Feature 4 -->
          <div
            :class="[
              'p-6 sm:p-7 rounded-3xl border transition-all duration-200 hover:-translate-y-1',
              darkMode ? 'bg-slate-900/60 border-slate-800 hover:border-slate-700' : 'bg-white border-slate-200 shadow-xs hover:border-slate-300'
            ]"
          >
            <div class="w-10 h-10 rounded-2xl bg-amber-500/10 text-amber-600 dark:text-amber-400 flex items-center justify-center mb-4">
              <CalendarClock class="w-5 h-5" />
            </div>
            <h3 class="text-base font-bold text-slate-900 dark:text-white mb-2">
              Fair Digital Waitlist
            </h3>
            <p class="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Join the virtual queue during high-demand peak hours. Get notified when your reserved appliance is freed.
            </p>
          </div>

          <!-- Feature 5 -->
          <div
            :class="[
              'p-6 sm:p-7 rounded-3xl border transition-all duration-200 hover:-translate-y-1',
              darkMode ? 'bg-slate-900/60 border-slate-800 hover:border-slate-700' : 'bg-white border-slate-200 shadow-xs hover:border-slate-300'
            ]"
          >
            <div class="w-10 h-10 rounded-2xl bg-teal-500/10 text-teal-600 dark:text-teal-400 flex items-center justify-center mb-4">
              <HeartHandshake class="w-5 h-5" />
            </div>
            <h3 class="text-base font-bold text-slate-900 dark:text-white mb-2">
              Courteous Peer Reminders
            </h3>
            <p class="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Polite anonymous collection nudges keep washing machines free without creating friction between roommates.
            </p>
          </div>

          <!-- Feature 6 -->
          <div
            :class="[
              'p-6 sm:p-7 rounded-3xl border transition-all duration-200 hover:-translate-y-1',
              darkMode ? 'bg-slate-900/60 border-slate-800 hover:border-slate-700' : 'bg-white border-slate-200 shadow-xs hover:border-slate-300'
            ]"
          >
            <div class="w-10 h-10 rounded-2xl bg-purple-500/10 text-purple-600 dark:text-purple-400 flex items-center justify-center mb-4">
              <ShieldCheck class="w-5 h-5" />
            </div>
            <h3 class="text-base font-bold text-slate-900 dark:text-white mb-2">
              Privacy-Preserving Identity
            </h3>
            <p class="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Only verified room numbers are shown on active units to prevent basket mix-ups. No phone numbers are shared.
            </p>
          </div>
        </div>
      </div>
    </section>

    <!-- ======================================================================= -->
    <!-- 5. HOW IT WORKS (STUDENT JOURNEY)                                       -->
    <!-- ======================================================================= -->
    <section id="how-it-works" class="py-16 sm:py-24 border-t transition-colors"
      :class="darkMode ? 'bg-[#0e1117] border-slate-800/80' : 'bg-slate-100/40 border-slate-200/80'"
    >
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div class="text-center max-w-2xl mx-auto mb-14 space-y-3">
          <div class="inline-flex items-center gap-1.5 text-xs font-bold text-sky-600 dark:text-sky-400 uppercase tracking-wider">
            <Sparkles class="w-3.5 h-3.5" />
            <span>Simple 3-Step Routine</span>
          </div>
          <h2 class="text-2xl sm:text-4xl font-black tracking-tight text-slate-900 dark:text-white">
            How WashQueue Works
          </h2>
          <p class="text-xs sm:text-sm text-slate-600 dark:text-slate-400">
            A frictionless routine that turns chaotic laundry chores into a relaxed, predictable habit.
          </p>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-8">
          <!-- Step 1 -->
          <div
            :class="[
              'p-7 rounded-3xl border relative transition-all duration-200 hover:-translate-y-1',
              darkMode ? 'bg-slate-900/60 border-slate-800 hover:border-slate-700' : 'bg-white border-slate-200 shadow-xs hover:border-slate-300'
            ]"
          >
            <div class="w-12 h-12 rounded-2xl bg-sky-500/10 text-sky-600 dark:text-sky-400 font-black text-lg flex items-center justify-center mb-5 border border-sky-500/20">
              01
            </div>
            <h3 class="text-lg font-bold text-slate-900 dark:text-white mb-2">
              Check Before You Walk
            </h3>
            <p class="text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
              Open the Laundry Hub from your desk or bed. See which machines in your hostel block are idle right now before lifting your basket.
            </p>
          </div>

          <!-- Step 2 -->
          <div
            :class="[
              'p-7 rounded-3xl border relative transition-all duration-200 hover:-translate-y-1',
              darkMode ? 'bg-slate-900/60 border-slate-800 hover:border-slate-700' : 'bg-white border-slate-200 shadow-xs hover:border-slate-300'
            ]"
          >
            <div class="w-12 h-12 rounded-2xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 font-black text-lg flex items-center justify-center mb-5 border border-indigo-500/20">
              02
            </div>
            <h3 class="text-lg font-bold text-slate-900 dark:text-white mb-2">
              Drop Clothes & Start Cycle
            </h3>
            <p class="text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
              Claim your unit in the hub, start your wash, and head back to your room. WashQueue monitors the cycle so you don't have to wait around.
            </p>
          </div>

          <!-- Step 3 -->
          <div
            :class="[
              'p-7 rounded-3xl border relative transition-all duration-200 hover:-translate-y-1',
              darkMode ? 'bg-slate-900/60 border-slate-800 hover:border-slate-700' : 'bg-white border-slate-200 shadow-xs hover:border-slate-300'
            ]"
          >
            <div class="w-12 h-12 rounded-2xl bg-teal-500/10 text-teal-600 dark:text-teal-400 font-black text-lg flex items-center justify-center mb-5 border border-teal-500/20">
              03
            </div>
            <h3 class="text-lg font-bold text-slate-900 dark:text-white mb-2">
              Get Buzzed & Pick Up
            </h3>
            <p class="text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
              When your cycle concludes, you receive an immediate alert to retrieve your clothes. Machines stay free for the next resident.
            </p>
          </div>
        </div>
      </div>
    </section>

    <!-- ======================================================================= -->
    <!-- 6. CAMPUS COMMUNITY VALUE (STUDENTS & WARDENS)                           -->
    <!-- ======================================================================= -->
    <section id="community" class="py-16 sm:py-24">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div class="text-center max-w-2xl mx-auto mb-14 space-y-3">
          <div class="inline-flex items-center gap-1.5 text-xs font-bold text-sky-600 dark:text-sky-400 uppercase tracking-wider">
            <Users class="w-3.5 h-3.5" />
            <span>Built For Campus Life</span>
          </div>
          <h2 class="text-2xl sm:text-4xl font-black tracking-tight text-slate-900 dark:text-white">
            Better for Residents. Better for Housing Staff.
          </h2>
          <p class="text-xs sm:text-sm text-slate-600 dark:text-slate-400">
            WashQueue is designed to make campus living harmonious for both the residents using the machines and the staff managing the facilities.
          </p>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-8 max-w-5xl mx-auto">
          <!-- For Residents -->
          <div
            :class="[
              'p-7 sm:p-8 rounded-3xl border flex flex-col justify-between transition-colors',
              darkMode ? 'bg-slate-900/60 border-slate-800' : 'bg-white border-slate-200 shadow-xs'
            ]"
          >
            <div>
              <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-bold bg-sky-500/10 text-sky-600 dark:text-sky-400 mb-4">
                For Hostel Residents
              </div>
              <h3 class="text-xl font-bold text-slate-900 dark:text-white mb-3">
                Reclaim Your Free Time
              </h3>
              <ul class="space-y-3 text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                <li class="flex items-center gap-2.5">
                  <Check class="w-4 h-4 text-sky-500 shrink-0" />
                  <span>No more wasted trips up and down hostel stairs.</span>
                </li>
                <li class="flex items-center gap-2.5">
                  <Check class="w-4 h-4 text-sky-500 shrink-0" />
                  <span>Know exactly when your laundry will be done.</span>
                </li>
                <li class="flex items-center gap-2.5">
                  <Check class="w-4 h-4 text-sky-500 shrink-0" />
                  <span>Protect your clean laundry from being dumped out of machines.</span>
                </li>
                <li class="flex items-center gap-2.5">
                  <Check class="w-4 h-4 text-sky-500 shrink-0" />
                  <span>Clear digital queues during busy exam and weekend rushes.</span>
                </li>
              </ul>
            </div>
            <div class="mt-6 pt-5 border-t border-slate-100 dark:border-slate-800">
              <NuxtLink
                to="/resident"
                class="inline-flex items-center gap-1.5 text-xs font-bold text-sky-600 dark:text-sky-400 hover:underline"
              >
                <span>Open Resident Laundry Hub</span>
                <ArrowRight class="w-3 h-3" />
              </NuxtLink>
            </div>
          </div>

          <!-- For Wardens & Admin -->
          <div
            :class="[
              'p-7 sm:p-8 rounded-3xl border flex flex-col justify-between transition-colors',
              darkMode ? 'bg-slate-900/60 border-slate-800' : 'bg-white border-slate-200 shadow-xs'
            ]"
          >
            <div>
              <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-bold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 mb-4">
                For Wardens & Administrators
              </div>
              <h3 class="text-xl font-bold text-slate-900 dark:text-white mb-3">
                Zero Laundry Room Disputes
              </h3>
              <ul class="space-y-3 text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                <li class="flex items-center gap-2.5">
                  <Check class="w-4 h-4 text-emerald-500 shrink-0" />
                  <span>Eliminate student arguments over washing machine turnover.</span>
                </li>
                <li class="flex items-center gap-2.5">
                  <Check class="w-4 h-4 text-emerald-500 shrink-0" />
                  <span>Maintain clean, organized, and unblocked laundry halls.</span>
                </li>
                <li class="flex items-center gap-2.5">
                  <Check class="w-4 h-4 text-emerald-500 shrink-0" />
                  <span>Flexible student registration policies (open or QR-verified).</span>
                </li>
                <li class="flex items-center gap-2.5">
                  <Check class="w-4 h-4 text-emerald-500 shrink-0" />
                  <span>Centralized fleet oversight across all hostel blocks.</span>
                </li>
              </ul>
            </div>
            <div class="mt-6 pt-5 border-t border-slate-100 dark:border-slate-800">
              <NuxtLink
                to="/login"
                class="inline-flex items-center gap-1.5 text-xs font-bold text-emerald-600 dark:text-emerald-400 hover:underline"
              >
                <span>Operator Admin Console Access</span>
                <ArrowRight class="w-3 h-3" />
              </NuxtLink>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ======================================================================= -->
    <!-- 7. FREQUENTLY ASKED QUESTIONS (FAQ)                                     -->
    <!-- ======================================================================= -->
    <section id="faq" class="py-16 sm:py-24 border-t transition-colors"
      :class="darkMode ? 'bg-[#0e1117] border-slate-800/80' : 'bg-slate-100/40 border-slate-200/80'"
    >
      <div class="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <div class="text-center mb-12 space-y-3">
          <div class="inline-flex items-center gap-1.5 text-xs font-bold text-sky-600 dark:text-sky-400 uppercase tracking-wider">
            <HelpCircle class="w-3.5 h-3.5" />
            <span>Got Questions?</span>
          </div>
          <h2 class="text-2xl sm:text-4xl font-black tracking-tight text-slate-900 dark:text-white">
            Frequently Asked Questions
          </h2>
        </div>

        <div class="space-y-3.5">
          <div
            v-for="(faq, idx) in faqs"
            :key="idx"
            :class="[
              'rounded-2xl border transition-all duration-200 overflow-hidden',
              darkMode ? 'bg-slate-900/60 border-slate-800' : 'bg-white border-slate-200 shadow-xs'
            ]"
          >
            <button
              @click="toggleFaq(idx)"
              class="w-full px-6 py-4.5 text-left flex items-center justify-between gap-4 cursor-pointer select-none"
            >
              <span class="text-sm sm:text-base font-bold text-slate-900 dark:text-white">
                {{ faq.q }}
              </span>
              <ChevronDown
                class="w-4 h-4 text-slate-400 shrink-0 transition-transform duration-200"
                :class="{ 'rotate-180': activeFaqIndex === idx }"
              />
            </button>

            <div
              v-show="activeFaqIndex === idx"
              class="px-6 pb-5 pt-1 text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed border-t border-slate-100 dark:border-slate-800/80"
            >
              {{ faq.a }}
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ======================================================================= -->
    <!-- 8. CALL TO ACTION BANNER                                                -->
    <!-- ======================================================================= -->
    <section class="py-14">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div class="relative rounded-3xl overflow-hidden bg-gradient-to-r from-sky-600 via-indigo-600 to-sky-700 p-8 sm:p-12 text-white shadow-xl">
          <!-- Decorative Glow -->
          <div class="absolute -right-16 -top-16 w-80 h-80 bg-white/10 rounded-full blur-2xl pointer-events-none" />

          <div class="relative max-w-2xl space-y-4">
            <h2 class="text-2xl sm:text-4xl font-black tracking-tight leading-tight">
              Ready for completely stress-free laundry days?
            </h2>
            <p class="text-sm sm:text-base text-sky-100 font-medium">
              Join your hostel's smart laundry hub, check machine availability from your desk, and never wait in laundry hallways again.
            </p>
            <div class="pt-2">
              <NuxtLink
                to="/resident"
                class="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl text-xs sm:text-sm font-extrabold text-sky-900 bg-white hover:bg-sky-50 shadow-md active:scale-95 transition-all"
              >
                <span>Launch Resident Laundry Hub</span>
                <ArrowRight class="w-4 h-4" />
              </NuxtLink>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ======================================================================= -->
    <!-- 9. CAMPUS FOOTER                                                        -->
    <!-- ======================================================================= -->
    <footer
      :class="[
        'w-full py-10 border-t transition-colors text-xs',
        darkMode ? 'bg-[#08090d] border-slate-800 text-slate-500' : 'bg-white border-slate-200 text-slate-600'
      ]"
    >
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div class="flex flex-col md:flex-row items-center justify-between gap-6">
          <!-- Campus Identity & System Name -->
          <div class="flex flex-col sm:flex-row items-center gap-3 text-center sm:text-left">
            <AppLogo mode="icon" :dark-mode="darkMode" size-class="h-7" />
            <div>
              <span class="font-bold text-slate-900 dark:text-white">WashQueue System</span>
              <span class="hidden sm:inline mx-2 text-slate-300 dark:text-slate-700">•</span>
              <span class="block sm:inline text-[11px] text-slate-400">
                {{ institutionName }} • {{ hostelName }}
              </span>
            </div>
          </div>

          <!-- Quick Navigation Links (Single Log In link for Resident & Admin) -->
          <div class="flex flex-wrap items-center justify-center gap-6 text-xs font-semibold">
            <NuxtLink to="/resident" class="hover:text-sky-600 dark:hover:text-sky-400 transition">
              Resident Laundry Hub
            </NuxtLink>
            <NuxtLink to="/login" class="hover:text-sky-600 dark:hover:text-sky-400 transition flex items-center gap-1">
              <LogIn class="w-3.5 h-3.5" />
              <span>Log In (Resident / Admin)</span>
            </NuxtLink>
            <a href="#product" class="hover:text-sky-600 dark:hover:text-sky-400 transition">
              Overview
            </a>
            <a href="#features" class="hover:text-sky-600 dark:hover:text-sky-400 transition">
              Features
            </a>
          </div>

          <!-- Status Indicator & Clock -->
          <div class="flex items-center gap-2 text-[11px] font-mono text-slate-400">
            <span class="w-2 h-2 rounded-full bg-emerald-500" />
            <span>Campus System Online</span>
            <span class="text-slate-300 dark:text-slate-700">•</span>
            <span>{{ currentTimeString }}</span>
          </div>
        </div>
      </div>
    </footer>
  </div>
</template>
