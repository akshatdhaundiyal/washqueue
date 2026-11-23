# WashQueue - Hostel Laundry Management & Smart Plug Telemetry System

**WashQueue** is a real-time hostel laundry management appliance built with a **Nuxt 4 / Vue 3** frontend, **FastAPI** backend, **Embedded SQLite & Cloud DB Sync**, **Native WebSockets (`/ws`)**, and **Wipro / Tuya Local Smart Plug Telemetry**.

---

## Technical Stack & Architecture

- **Frontend**: Nuxt 4 (Vue 3), Tailwind CSS (`darkMode: 'class'`), Native WebSocket Client (`useLocalWebSocket`), Lucide Icons, `@supabase/supabase-js` (Cloud fallback)
- **Typography Engine**: **Plus Jakarta Sans** (Primary UI & headings) paired with **JetBrains Mono** (`tabular-nums`, live stopwatch, power draws, voltages, telemetry counters, IP/MAC addresses)
- **Backend Engine**: FastAPI, SQLAlchemy 2.0, `aiosqlite`, `asyncpg`, Pydantic v2, `tinytuya`
- **Smart Plug Integration**: Provider-agnostic adaptive local socket polling over LAN (persistent connection pool on port 6668, 10s active / 30s idle cadence, per-device `asyncio.Lock`, adaptive timeout sensitivity, 3-miss grace buffer) with progressive exponential failure backoff (30s $\rightarrow$ 60s $\rightarrow$ 120s $\rightarrow$ 240s) and Tuya OpenAPI cloud fallback featuring real-time unplugged/offline validation and machine state synchronization (safeguarding resident views from false-positive booking)
- **Database Architecture**: Embedded SQLite (`washqueue.db`) primary edge database + Zero-Cost Cloud Sync Engine ($0/month) utilizing Supabase Free Tier PostgreSQL with row-level pessimistic locking (`claim_machine`, `clear_machine` RPCs) and Row-Level Security (RLS)
- **Zero-Inbound Cloud-to-Edge Sync**: Pure outbound HTTPS communication (10s polling) from hostel edge appliance to Supabase, bypassing campus firewall restrictions and avoiding Vercel serverless invocation caps
- **Hardware-Gated Electricity Interlock**: Smart plug relays stay unpowered (OFF) until booked via frontend; 15-minute start grace window auto-cancels if 0W power persists; power remains energized during cycle completion (`idle_full`) for magnetic door lock release, cutting power only when laundry is collected and cleared
- **Python Project Management**: Powered natively by **`uv`** (`pyproject.toml`, `uv.lock`, `uv run`)

* For centralized navigation across all guides and plans, visit the **[Documentation Hub](docs/README.md)**.
* For product vision, user personas, and functional requirements, see **[PRD.md](docs/PRD.md)**.
* For architectural diagrams and data flows, see **[architecture.md](docs/architecture.md)**.
* For smart plug telemetry, adaptive polling, and socket resilience, see **[smart_plug_telemetry.md](docs/smart_plug_telemetry.md)**.
* For database portal documentation, see **[database_portal.md](docs/database_portal.md)**.
* For milestone checkpoints (1–31), see **[milestones.md](docs/milestones.md)**.
* For deep engineering notes on hardware constraints, see **[docs/solutions/](docs/solutions/)**.

---

## Key Features & Capabilities

### 1. Reusable SVG Logo & Brand Hierarchy Component
- **`<AppLogo />` ([`AppLogo.vue`](file:///d:/lab/projects/washqueue/frontend/app/components/AppLogo.vue))**: Globally auto-imported component rendering the custom SVG vector lockup.
  - Supports `mode="full"` (complete 440×120 wordmark with washer drum mark, "Wash", sky-blue "Queue", and "HOSTEL LAUNDRY IOT" tagline) and `mode="icon"` (aspect-square 100×100 mark).
  - **Auto-Theme Adaptive**: Automatically resolves active theme from `useAppTheme()`—"Wash" renders in `#FFFFFF` in dark mode and `#191D24` in light mode with zero configuration.
  - **Collision-Proof Gradients**: Dynamically namespaces SVG linear gradient IDs per instance to prevent DOM gradient collisions.
- **`<AppBranding />` ([`AppBranding.vue`](file:///d:/lab/projects/washqueue/frontend/app/components/common/AppBranding.vue))**: Composite branding lockup displaying:
  1. WashQueue Logo (Icon or Full)
  2. Vertical Divider
  3. University / Organization Logo & Name
  4. Hostel / Residence Hall Name & Crest

### 2. Institutional Branding Customization Suite
- **Admin Configuration Portal ([`UsersSettingsTab.vue`](file:///d:/lab/projects/washqueue/frontend/app/components/admin/UsersSettingsTab.vue))**:
  - Located in Tab 4 ("Users & Settings") of the Operator Admin Console.
  - Allows operators to configure **University/Organization Name**, **Short Code**, and **Logo** (via URL or local file upload).
  - Allows configuration of **Hostel/Hall Name**, **Floor Location**, and **Hostel Crest/Logo** (via URL or local file upload).
  - **Live Header Preview**: Instantaneous side-by-side Light Mode and Dark Mode preview cards showing real-time header rendering as you edit.
  - **Auto-Persistence**: Saves immediately to `localStorage` via [`useHostelBranding.ts`](file:///d:/lab/projects/washqueue/frontend/app/composables/useHostelBranding.ts) and syncs across all headers, sidebars, and the login portal.

### 3. Modern Responsive Layout (Desktop Left Column + Mobile Header)
- **Desktop View**: Clean left navigation sidebar (`<aside>`) containing branding, navigation tabs (**Home Status**, **Appliances Hub**, **Resident Profile**, **Settings**), Admin Console shortcut, Common Login shortcut, light/dark theme switcher, and bottom resident preview.
- **Mobile View**: Edge-to-edge native mobile header with **AppBranding**, **Notification Bell**, **Settings**, and **User Avatar** (the sole mobile navigation route to Profile). Clean floating bottom pill dock for fast switching between **Home** and **Appliances** with live free machine counter badge.

### 4. Tabular Telemetry, Typography & Color Consistency
- **Plus Jakarta Sans**: High x-height, contemporary geometric typography for all interface labels, headings, modal dialogs, and buttons.
- **JetBrains Mono**: Crisp monospace digits with `tabular-nums` (`font-variant-numeric: tabular-nums`) applied across all timers (`28 min running`), live wattages (`340W`, `0W`), appliance badges (`46m ON`, `DONE (18m)`), grid voltages (`234.1V`), and database query outputs. Digits never twitch or shift when incrementing.
- **100% Theme Color Parity**: Full audit completed—eliminated legacy low-contrast colors (`#86948a`) and dark-only table containers. Light mode provides high-contrast, beautiful slate typography and crisp borders across all admin tabs, modals, and tables.

### 5. Unified Common Login Portal (`/login`)
- Dual-role authentication hub serving both **Resident Students** and **Hostel Administrators**.
- **Resident Role**: Secure login using Room Number and Password with double-sharing room support. Gated against unapproved accounts.
- **Admin Role**: Protected by administrative security PIN, verified through secure server-side session checks and unlocking the Operator Console.

### 6. Dynamic 1-Minute Rotating Cryptographic QR Station
- **Physical Desk Kiosk**: Physical-presence verification using a 60-second rotating QR station running on a dedicated tablet at the laundry reception desk.
- **Cryptographic Signatures**: Powered by HMAC-SHA256 tokens (`qr_service.py`):
  $$\text{Token} = \text{hostel\_id} \,.\, \text{timestamp} \,.\, \text{nonce} \,.\, \text{HMAC}_{24}(\dots)$$
- **360-Second Grace Window**: 60s rotation on kiosk + 300s grace window once opened on student phones to ensure a smooth, unhurried registration experience.
- **Fullscreen Kiosk Mode**: High-contrast reception view (`AdminQrKioskModal.vue`) featuring high-contrast vector SVG QR rendering, circular SVG countdown ring, and hostel branding.
- **Zero Dummy Data**: Complete removal of mock campus directories, fake one-tap buttons, and hardcoded room numbers.

### 7. Student Registration Request & Administrator Approval Workflow
- **Gated Onboarding**: Students scan the desk QR code to open the verified registration form. Direct visits to `/login` display a helpful "Hostel Desk QR Required" guidance view.
- **Pending Status**: Newly registered accounts are created in `status: "pending"`. Login attempts before approval are blocked with **HTTP 403 Forbidden** and an informative guidance banner.
- **Operator Review Queue**: Dedicated `PENDING_REGISTRATION_REQUESTS` queue card in the Operator Console (`UsersSettingsTab.vue`) showing applicant name, room number, mobile number, and local submission timestamp.
- **1-Click Actions**: Operators can immediately approve (`✓ Approve Resident`) or reject (`✕ Reject`) applicants. Approved residents can instantly sign in and claim appliances.
- **Database Migrations**: Alembic migrations (`backend/alembic/`) run automatically at backend startup and bring new and legacy SQLite databases to the latest schema. After changing `app/models.py`, generate one with `cd backend && uv run alembic revision --autogenerate -m "describe change"`.

### 8. Hostel Local Timezone Localization Engine
- **Configurable Campus Timezone**: Configurable via Operator Console (defaults to `Asia/Kolkata` - IST).
- **Universal Local Conversion**: Automatically converts all backend UTC timestamps (`Z`) to the hostel's active local timezone across all student and admin views.
- **12h / 24h Clock Preference**: Interactive toggle for 12-hour AM/PM or 24-hour military time formats, reactively updated via the `useAppTimezone()` composable.

### 9. Operator Admin Console (`/admin`)
- Built with the exact same left sidebar navigation structure as the main app.
- 4 comprehensive operator management modules:
  1. **Fleet & Bookings Hub**: Real-time status, motor power indicators, and student identities.
  2. **Smart Plugs & Tuya IoT Nodes**: 1-second telemetry readings, relay remote toggles, and calibration modals.
  3. **Database Portal**: Interactive SQL execution console and schema viewer with JSON export.
  4. **Users & Settings**: Searchable resident directory with multi-sharing room badges, the **Pending Registration Requests** review queue, the **Resident Onboarding QR Station**, and the **Institution & Hostel Branding Portal**.
- Desktop telemetry header with live sub-10ms WebSocket connection indicator and 1-second auto-refresh toggle.

### 10. Modular Component Architecture
- Completely refactored from large monolithic templates into focused, single-responsibility components:
  - `frontend/app/components/hub/`: `AppSidebar.vue`, `AppTopHeader.vue`, `HomeHeroMachine.vue`, `OverviewCards.vue`, `ApplianceCard.vue`, `ResidentProfileView.vue`, `SettingsModal.vue`, `MobileBottomNav.vue`.
  - `frontend/app/components/admin/`: `AdminSidebar.vue`, `AdminTopHeader.vue`, `AdminMetricsBanner.vue`, `AdminAuthOverlay.vue`, `FleetTab.vue`, `IotTab.vue`, `DatabasePortalTab.vue`, `UsersSettingsTab.vue`, `AdminQrKioskModal.vue`, etc.
  - `frontend/app/components/common/`: `AppLogo.vue`, `AppBranding.vue`.

### 11. Student Registration & Multi-Sharing Room Support
- Uniqueness is keyed on `(Student Name, Room Number)`. Roommates share the same room number without credential collisions.
- **Public Dashboard (`/`)**: Displays anonymized status (**`"Occupied by Resident"`**) to protect privacy while showing live cycle progress and power state.
- **Operator Console (`/admin`)**: Unmasks exact student identities (**Name**, **Room Number**, **Mobile Phone**, **Start Time**) for management auditing.

### 12. Smart Plug Telemetry, Resilience Engine & Visual Calibration Studio
- **Persistent Connection Pooling**: Reuses established TCP connections on port 6668 via `_device_pool`, eliminating socket churn and slashing query latency to ~15ms.
- **Per-Device Concurrency Serialization**: `asyncio.Lock` per plug serializes background polling and manual switch toggles to eliminate intra-process port collisions.
- **Adaptive Timeout Sensitivity**: Fast 1.5s probe on persistent sockets, expanding to 3.5s with retry on connection loss.
- **3-Miss Grace Buffer**: Requires 3 consecutive failed ticks before marking a plug offline in the UI, eliminating transient Wi-Fi drops and sleep wake-up flicker.
- **15-Second Cloud Cooldown**: Seamlessly falls back to Tuya Cloud API during mobile app usage, avoiding port hammering.
- **Safe Physical NIC Binding**: `BoundOutletDevice` binds specifically to the local physical NIC (`192.168.1.12`), bypassing VPN / Tailscale route metric overrides with zero global socket monkey-patching.
- **Card-Tap Resident Telemetry**: Tapping any washing machine card on the student dashboard pops up its **4-hour historical power consumption curve**.
- **Visual Threshold Calibration Studio (Admin UI)**:
  - Accessible via `/admin` -> **IoT & Smart Plugs** -> **Visual Calibration Studio**.
  - **⚡ Auto-Detect from Graph**: 1-click automatic analysis of the power curve—calculates baseline standby wattage, detects soak pauses, and snaps thresholds to optimal values.
  - **🧪 Simulate Test Cycle**: Injects a synthetic 25-minute wash cycle directly into the database in 1 click for instant algorithm testing without running physical appliances.
  - **6 Appliance Profile Presets**: Pre-configured profiles for **Top-Load Pulsator (Deep Soak)**, **Front-Load Inverter DD**, **Front-Load Heated (Steam)**, **Compact Washer**, **Commercial Dryer**, and **Custom Tuning**.
  - **Interactive Drag-and-Drop SVG Chart**: Drag horizontal threshold lines directly on the live curve to adjust active motor cutoff and soak idle cutoff.
- **Dual-Series Curves**:
  - **🟢 Local LAN / WebSocket (`#10b981`)**: Smooth solid emerald gradient curve for ~1-second high-density local telemetry (<20ms latency).
  - **🔷 Tuya Cloud Fallback (`#06b6d4`, `◆`)**: Cyan diamond point markers and dashed connector lines.
- **Crash-Resilient Persistence**: Primary database (`washqueue.db`) runs in SQLite **WAL mode** (`journal_mode=WAL`), ensuring atomic disk sync and concurrent non-blocking reads/writes.

### 13. CLI Telemetry Logging & Smart Dual-Mode Suite
- **`read_plug.py`**: Instant live plug diagnostic tool with **smart dual-mode**—streams from active backend API or direct socket if backend is stopped.
- **`record_telemetry.py`**: High-frequency 1s telemetry recorder that streams live metrics, logs to CSV & SQLite, and auto-calibrates thresholds upon cycle completion (with backend stream auto-routing).
- **`simulate_wash_cycle.py`**: Synthetic cycle generator creating realistic physics-based power curves for multi-stage washers.
- **`tune_from_csv.py`**: Offline replay tool to benchmark debounce and threshold combinations against any saved CSV run.
- **`export_telemetry.py`**: Quick dump tool for exporting historical SQLite telemetry to CSV or JSON.

### 14. Strict Role-Based Architecture & Authentication
- **Unified Login Portal (`/login`)**: Single authentic point of entry for residents (Room Number + Password) and operators (Admin PIN).
- **Zero Prototype Clutter**: Clean navigation separation—student interface focused on laundry workflows with `<LogOut />`, operator console dedicated to IoT fleet management and institutional controls.
- **Operator Console**: Exclusively dedicated to hostel fleet management, IoT telemetry, database inspection, and institutional identity, protected by a secure **`Lock Admin Session`** control.

### 15. Zero-Cost Cloud-to-Local Sync & Hardware-Gated Electricity Security
- **$0/Month Cloud Cost**: Static frontend hosted on Vercel Free Tier + Supabase Free Tier PostgreSQL database. The local edge appliance syncs directly with Supabase via outbound HTTPS REST calls, bypassing Vercel's 100k serverless monthly quota entirely.
- **Zero Inbound Ports at Hostel**: Edge appliance inside the hostel initiates all network connections outbound. Requires zero port forwarding, dynamic DNS, or public IP addresses.
- **Hardware-Gated Electricity Interlock** (opt-in: set `RELAY_INTERLOCK=true` on the backend; the edge agent must be connected over the bridge WebSocket, otherwise claiming a plugged machine returns 503):
  - Smart plug sockets remain powered **OFF** when machines are unbooked.
  - Claiming a machine via the frontend immediately energizes the relay and starts a 15-minute start grace window.
  - If 0W persists for 15 minutes without motor agitation ($\ge 10\text{W}$), the booking auto-cancels and the relay cuts power.
  - Relays remain energized during `idle_full` to ensure electronic washer door locks release.
  - Relay cuts power only after the student confirms laundry collection and clears the machine.

---

## Setup Instructions

### 1. Database Setup
- **Local Edge Database**: Out of the box, WashQueue automatically creates and seeds `backend/washqueue.db` using SQLite upon backend startup. Zero database setup required!
- **Cloud Database (Optional for remote 4G/5G mobile access)**: Run `supabase_schema_v2.sql` in your Supabase SQL editor.

### 2. Backend Environment Config
Create a `.env` file in the repository root and `backend/` directory:
```env
# Database & App Configuration
DATABASE_URL=sqlite+aiosqlite:///./washqueue.db
TELEMETRY_POLL_INTERVAL=10

# Tuya Cloud API & Gateway Configuration
TUYA_ACCESS_ID=your_access_id
TUYA_ACCESS_SECRET=your_access_secret
TUYA_REGION=in
TUYA_CLOUD_TIME_OFFSET_SECONDS=0
```
> **Note**: Specific hardware plug credentials and admin PINs belong in the database, not in `.env`. See [docs/hardware_credentials_reference.example.md](docs/hardware_credentials_reference.example.md) for credentials reference and reseed commands.

### 3. Frontend Environment Config
Create a `.env` file in the `frontend/` directory:
```env
API_BASE_URL="http://localhost:8000"
```

---

## Running the Application Locally with `uv`

### Step A: Start the FastAPI Backend using `uv`
Ensure Python 3.11+ and `uv` are installed:

```bash
cd backend

# Synchronize dependencies natively with uv
uv sync

# Start the FastAPI dev server with auto-reload using uv
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Interactive API documentation: `http://localhost:8000/docs`.

### Step B: Start the Nuxt 4 Frontend
Open a separate terminal window:

```bash
cd frontend
npm install
npm run dev
```
Navigate to `http://localhost:3000`.

### Step C: Start the Local Edge Daemon (Cloud-to-Local Synchronization)
For installations operating with the cloud architecture, run the edge sync daemon inside the hostel LAN:

```bash
cd backend

# Runs the 10s outbound sync loop against Supabase and manages local smart relays
uv run python -m app.edge_daemon
```

---

## Running via Docker Compose

```bash
docker compose up --build
```
- **Student Dashboard**: `http://localhost:3000`
- **Operator Console**: `http://localhost:3000/admin` (Default PIN: `1234`)
- **Common Login Portal**: `http://localhost:3000/login`
- **Interactive API Docs**: `http://localhost:8000/docs`
