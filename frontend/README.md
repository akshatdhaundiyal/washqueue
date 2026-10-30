# WashQueue Frontend — Nuxt 4 & Vue 3 Client Application

The WashQueue frontend is a real-time, responsive Progressive Web App built with **Nuxt 4**, **Vue 3 (Composition API)**, and **Tailwind CSS**. It serves both hostel resident students and facility operators.

---

## 🏛️ Architecture & Component Layout

```
frontend/app/
├── components/
│   ├── admin/               # Operator Console management tabs & modals
│   │   ├── settings/        # First-run Setup Wizard & branding controls
│   │   ├── FleetTab.vue     # Washing machine fleet & live booking cards
│   │   ├── IotTab.vue       # Smart plug telemetry gauges & remote relays
│   │   ├── DatabasePortalTab.vue  # Interactive SQL query console & table browser
│   │   ├── UsersSettingsTab.vue   # Resident directory, QR station & branding
│   │   └── AdminQrKioskModal.vue  # Fullscreen reception desk QR kiosk
│   ├── hub/                 # Resident student portal modules
│   │   ├── HomeHeroMachine.vue    # Active laundry countdown stopwatch
│   │   ├── ApplianceCard.vue      # Individual machine card with tap-to-graph
│   │   ├── PowerGraphModal.vue    # 4-hour historical wattage curve visualizer
│   │   ├── ResidentProfileView.vue # Resident guidelines & identity badge
│   │   └── AppTopHeader.vue       # Sticky mobile header with branding & notifications
│   └── common/
│       ├── AppLogo.vue      # Vector SVG logo with isolated instance gradients
│       └── AppBranding.vue  # Composite hierarchy (Logo + Institution + Hostel)
├── composables/             # Reactive state engines
│   ├── useAppTheme.ts       # Dark & Light mode toggle with localStorage sync
│   ├── useAppTimezone.ts    # UTC to hostel local timezone formatter (12h/24h)
│   ├── useHostelBranding.ts # Dynamic institutional branding & crest manager
│   └── useLocalWebSocket.ts # Sub-10ms native WebSocket client (/ws)
└── pages/
    ├── index.vue            # Resident Laundry Hub (/)
    ├── resident.vue         # Dedicated Mobile Resident Hub with Supabase RPC booking & 15m grace countdown (/resident)
    ├── login.vue            # Unified Student Sign-In & Admin PIN Unlock (/login)
    └── admin.vue            # Operator Admin Console (/admin)
```

---

## 🎨 Design System & Typography Engine

* **Plus Jakarta Sans**: High-contrast geometric sans-serif applied across all headings, cards, and interactive controls.
* **JetBrains Mono (`tabular-nums`)**: Fixed-width monospace digits applied to stopwatches, live wattages, voltages, and database rows to eliminate jitter.
* **Adaptive Theme Engine**: Seamless toggle between dark mode (deep zinc/slate) and light mode with 100% WCAG contrast parity.

---

## ⚡ Real-Time WebSockets (`useLocalWebSocket`)

The client connects directly to the FastAPI backend WebSocket endpoint (`/ws`).
* **Instantaneous Telemetry Updates**: Incoming power readings (Watts, Volts, Current, Switch state) update UI meters in `<10ms` without HTTP polling.
* **State Machine Broadcasts**: Automatic status transitions (`available` $\rightarrow$ `in_use` $\rightarrow$ `idle_full`) reflect immediately across all open browsers.

---

## 🚀 Getting Started

### 1. Install Dependencies
```bash
npm install
```

### 2. Environment Configuration
Create a `.env` file in `frontend/`:
```env
API_BASE_URL="http://localhost:8000"
```

### 3. Start Development Server
```bash
npm run dev
```
The application will be available at `http://localhost:3000`.

### 4. Build for Production
```bash
npm run build
npm run preview
```
