# Product Requirement Document (PRD)
# WashQueue — Intelligent Hostel Laundry & IoT Fleet Management System

**Document Version:** 2.2.0  
**Status:** Approved / Active Production Baseline  
**Product Lead:** Lead Product Manager (IoT & Campus Solutions)  
**Engineering Leads:** Full-Stack & Embedded Systems Engineering  
**Target Release:** v2.2 (Edge Appliance + LAN Telemetry + Cryptographic Kiosk)  
**Last Updated:** September 2026  
**Target Environment:** University & Institutional Student Hostels, Coliving Campuses, Residential Halls  

---

## 1. Executive Summary & Product Vision

### 1.1 The Elevator Pitch
**WashQueue** is an offline-first, hybrid edge-cloud laundry management appliance designed specifically for high-density student hostels and coliving spaces. By fusing non-invasive IoT smart plug telemetry, cryptographic physical-presence onboarding, and real-time WebSocket state machines, WashQueue transforms chaotic, high-friction communal laundry rooms into a predictable, transparent, and self-regulating campus utility.

### 1.2 Core Value Proposition
- **For Students:** Zero wasted trips down flights of stairs, live wash cycle stopwatches, real-time power draw graphs, fair virtual queueing, and a polite nudge system for abandoned clothes.
- **For Hostel Wardens & Operators:** Absolute visibility into laundry room utilization, unmasked accountability audits for machine abuse, zero-trust cryptographic desk onboarding, remote emergency power cutoffs, and 100% offline survivability during campus internet blackouts.
- **For Campus IT & Facilities:** Plug-and-play edge appliance running on lightweight hardware with embedded SQLite WAL storage, zero required cloud subscriptions, automated local LAN socket pooling, and zero router port-forwarding requirements.

---

## 2. Problem Statement & Operational Context

### 2.1 The Reality of Hostel Laundry
In university hostels housing 200 to 1,000+ residents per block with 4 to 12 shared washing machines, laundry is one of the most volatile sources of daily interpersonal friction:
1. **The "Phantom Laundry Trip":** Students haul heavy baskets of dirty laundry across floors or buildings only to find all machines running with 35+ minutes remaining, or idle machines filled with wet clothes whose owners never returned.
2. **Abandoned Clothes ("Laundry Hostage"):** When a wash cycle ends, clothes sit in the drum for hours. Subsequent students face an uncomfortable dilemma: wait indefinitely, or touch another person's wet clothing to empty the machine, frequently triggering disputes ("laundry rage").
3. **Inaccurate Machine Timers:** Built-in washing machine digital displays are notoriously optimistic (e.g., staying at "1 minute remaining" for 12 minutes during spin balancing or drain cycles). Students cannot plan their schedules reliably.
4. **Credential Sharing & Rogue Signups:** Standard web-based systems suffer from link sharing, enabling nonresident friends or students from adjacent hostels to book slots, overload machines, and circumvent warden oversight.
5. **Roommate Room-Sharing Collisions:** University dormitories place 2 to 4 students per room. Traditional property management software relies on Room Number as a unique key, causing roommates to overwrite each other's credentials or bookings.
6. **Institutional Network Hostility:** Campus Wi-Fi networks enforce aggressive Client/AP isolation, frequent DHCP lease renewals, intermittent WAN outages, and strict firewalling, causing traditional cloud-dependent IoT solutions to fail.

### 2.2 Quantified Impact of Inaction
| Friction Point | Current Manual Reality | WashQueue Target Metric |
| :--- | :--- | :--- |
| **Idle Drum Post-Cycle Time** | 45–90 minutes clothes sit idle | < 8 minutes average collection latency |
| **Wasted Student In-Person Checks** | 3.2 round-trips per wash load | 0 manual reconnaissance trips |
| **Warden Laundry Dispute Tickets** | 15–25 complaints per week per wing | < 1 complaint per month |
| **System Downtime on WAN Outage** | 100% outage on standard SaaS | 0% downtime on local hostel LAN |
| **Unauthorized Non-Resident Bookings**| 12–18% of all peak cycle loads | 0% (gated by dynamic cryptographic desk QR) |

---

## 3. Target Audiences & User Personas

### 3.1 Persona 1: The Resident Student
* **Name:** Rohan Sharma (Undergraduate, 3rd Year B.Tech)
* **Living Situation:** Double-sharing room (Room B-214) with roommate Aditya.
* **Behaviors & Habits:** Highly constrained schedule between lectures, labs, and assignments. Washes clothes 1–2 times weekly, usually during late evenings or Sunday mornings.
* **Pain Points:** 
  - Frustrated by walking down 3 flights of stairs carrying laundry only to find machines occupied or finished loads blocking drums.
  - Hates having strangers dump his clean clothes on a dusty countertop because he was 10 minutes late collecting them.
  - Wants privacy—does not want his full name broadcast to the entire hostel floor.
* **Key Needs:** Instant mobile status check, accurate cycle countdowns, proactive alerts when clothes are done, anonymous public dashboard, simple nudge ping.

### 3.2 Persona 2: The Hostel Warden / Administrative Operator
* **Name:** Mr. K. V. Rao (Hostel Superintendent & Facilities Warden)
* **Responsibilities:** Maintains order, manages infrastructure, prevents damage to college property, resolves inter-student disputes, oversees maintenance staff.
* **Pain Points:**
  - Flooded with complaints about students monopolizing washing machines overnight.
  - Accusations of favoritism or stolen clothing.
  - No technical background; cannot manage complex Kubernetes clusters or cloud databases.
  - Needs unmasked audit trails (Who used Washer 3 at 2:00 AM? Who left clothes in Washer 1?).
* **Key Needs:** Single-PIN protected admin portal, 1-click student verification/approval queue, dynamic desk kiosk QR that prevents outside registration, live aggregate telemetry, and remote power cutoff switches.

### 3.3 Persona 3: The Campus Facilities & Electrical Technician
* **Name:** Satish Kumar (Campus Electrician & Network Tech)
* **Responsibilities:** Smart plug installations, wiring, voltage stabilization, network troubleshooting.
* **Pain Points:**
  - Fluctuating campus grid voltage (200V–255V) tripping breakers.
  - Machine heating coils drawing 2,000W+ on high-temp cycles.
  - Smart plugs losing Wi-Fi connection when students power off switchboards.
* **Key Needs:** Instant plug status badges, 1-second voltage and wattage readouts, auto-detect calibration for top-load vs front-load profiles, and offline diagnostic CLI tools.

---

## 4. Product Vision, Strategic Goals & Non-Goals

### 4.1 Strategic Goals (North Star)
1. **Zero-Friction Laundry Flow:** Reduce average machine turnaround time between washes to under 5 minutes through automated cycle completion detection and automated nudges.
2. **True Edge Autonomy:** The core laundry system must function with 100% feature parity over local hostel Wi-Fi, completely independent of external internet connectivity.
3. **Physical-Presence Trust Boundary:** Resident accounts cannot be created remotely; physical access to the laundry reception desk is required for onboarding.
4. **Non-Invasive IoT Telemetry:** Extract granular machine operating states (Washing, Soaking, Rinsing, Spinning, Finished, Standby) purely through external 16A smart plug power telemetry without modifying machine internals or voiding warranties.

### 4.2 Non-Goals (Explicitly Out of Scope for v2.x)
- **Native App Store Binaries:** No dedicated Swift (iOS) or Kotlin (Android) native apps. WashQueue is strictly delivered as a high-performance, mobile-optimized Progressive Web App (Nuxt 4 / PWA) accessible via local browser URL.
- **Pay-Per-Wash Payment Gateways:** WashQueue does not process monetary credit card, UPI, or coin transactions. Appliance access is treated as an institutional hostel amenity managed through fair virtual queueing.
- **Robotic Drum Unloading:** Clothes must still be manually transferred by human residents. The system automates communication, tracking, and accountability, not physical handling.
- **Proprietary Hardware Manufacturing:** WashQueue does not build custom circuit boards; it leverages mass-market, commercially available Tuya/Wipro 16A Wi-Fi smart plugs running on standard protocols.

---

## 5. System Architecture & Tech Stack

```
                                  +-------------------------------------------------------------+
                                  |                 HOSTEL LOCAL AREA NETWORK (LAN)             |
                                  |                                                             |
+--------------------------+      |    +--------------------+       +-------------------------+ |
|   Resident Mobile / PC   | <=======> | Nuxt 4 (Vue 3)     | <===> | FastAPI Backend         | |
|   (Browser / Local URL)  | (WS/HTTP) | Tailwind CSS       | (HTTP)| (Python / uv Engine)    | |
+--------------------------+      |    | JetBrains Mono     |       +-------------------------+ |
                                  |    +--------------------+                    |              |
+--------------------------+      |                                              |              |
|   Reception Desk Tablet  | <=======> [Fullscreen Dynamic QR Kiosk (60s HMAC)]  |              |
+--------------------------+      |                                              |              |
                                  |          +-----------------------------------+              |
                                  |          |                     |             |              |
                                  |          v                     v             v              |
                                  |   +-------------+       +-------------+  +---------------+  |
                                  |   | SQLite WAL  |       | WebSocket   |  | Persistent    |  |
                                  |   | washqueue.db|       | Server /ws  |  | Socket Pool   |  |
                                  |   +-------------+       +-------------+  | (Port 6668)   |  |
                                  |                                          +---------------+  |
                                  |                                                  |          |
                                  |                                                  v          |
                                  |                                          [Tuya/Wipro Plugs] |
                                  +--------------------------------------------------|----------+
                                                                                     |
                                          (Optional Fallback on WAN Active)          v
                                  +-------------------------------------------------------------+
                                  |                   REMOTE CLOUD LAYER                        |
                                  |   Tuya Cloud OpenAPI  <--->  Supabase Cloud PostgreSQL DB   |
                                  |   (Pulsar MQ Stream)         (Remote 4G/5G Resident Sync)   |
                                  +-------------------------------------------------------------+
```

### 5.1 Technology Selection Matrix
| Tier | Technology | Justification & Architectural Role |
| :--- | :--- | :--- |
| **Frontend Framework** | **Nuxt 4 (Vue 3 Composition API)** | SSR/SPA hybrid speed, modular file-based routing, ultra-fast reactivity, zero bundle bloat. |
| **Styling & Design System** | **Tailwind CSS (`class` dark mode)** | Utility-first responsive design, custom color design tokens, light/dark mode parity. |
| **Typography Engine** | **Plus Jakarta Sans + JetBrains Mono** | High-readability geometric UI text paired with `tabular-nums` monospace numbers for twitch-free real-time telemetry meters. |
| **Backend Framework** | **FastAPI (Python 3.11+)** | High-throughput asynchronous I/O, native Pydantic v2 data validation, OpenAPI interactive docs. |
| **Package & Env Manager** | **`uv` by Astral** | 10–100x faster than standard `pip`/`poetry`, deterministic dependency resolution (`uv.lock`), atomic `uv run`. |
| **Primary Edge Storage** | **Embedded SQLite (`washqueue.db`)** | 100% offline autonomy, zero database server configuration, zero RAM footprint overhead. |
| **SQLite Concurrency Mode**| **Write-Ahead Logging (`PRAGMA journal_mode=WAL`)** | Eliminates database write locks; permits concurrent background telemetry ingestion during user reads. |
| **Local Telemetry Protocol**| **`tinytuya` over TCP port 6668** | Direct binary payload exchange over local LAN with AES-128 payload encryption; ~15ms roundtrip latency. |
| **Remote Cloud Fallback** | **Supabase PostgreSQL + Tuya Cloud** | Optional secondary sync layer for off-campus resident checks over 4G/5G cellular data. |

---

## 6. Detailed Functional Requirements (FRs)

### FR-1: Real-Time Machine Availability & Dynamic Status Engine
- **ID:** `FR-1.0` | **Priority:** P0 (Must Have)
- **Description:** Provide students with a live, glanceable overview of all laundry room appliances with zero manual page refreshing.
- **State Machine Specifications:**
  - `available`: Machine is powered on/standby, power consumption $< 3\text{W}$, drum empty, ready for booking. Rendered with emerald badge (`#10b981`).
  - `in_use`: Machine is actively claimed by a student, motor running or in active wash cycle. Rendered with rose badge (`#f43f5e`) and a live countdown stopwatch.
  - `idle_full`: Wash cycle has concluded (detected by electrical power dropping to standby for $> 2$ minutes), but clothes have not been collected. Rendered with amber badge (`#f59e0b`).
  - `offline`: Smart plug fails to respond to 3 consecutive telemetry ticks. Rendered with slate badge (`#64748b`).
- **Telemetry-Driven State Transitions:**
  $$\text{Power} > \text{Active Cutoff (e.g. 5W)} \implies \text{Mark Motor Running}$$
  $$\text{Power} \le \text{Standby Cutoff for } \ge \text{Debounce Seconds} \implies \text{Mark Cycle Concluded} \rightarrow \text{Transition to } \mathtt{idle\_full}$$
- **Acceptance Criteria:**
  - Status transitions must reflect on all connected client browsers within $\le 500\text{ms}$ via native WebSockets (`/ws`).
  - Timers must calculate the live delta between `estimated_end_at` and current wall-clock time in tabular monospace digits (`JetBrains Mono`).

---

### FR-2: Cryptographic Dynamic QR Onboarding Station
- **ID:** `FR-2.0` | **Priority:** P0 (Must Have)
- **Description:** Prevent remote link sharing, unauthorized signups, and out-of-hostel spam by physically gating user registration behind a dynamic rotating QR kiosk running on a dedicated tablet at the hostel laundry reception desk.
- **Cryptographic Token Architecture:**
  - Tokens are signed via HMAC-SHA256:
    $$\text{Token} = \text{hostel\_id} \,.\, \text{timestamp} \,.\, \text{nonce} \,.\, \text{HMAC}_{24}(\text{hostel\_id} \mathbin{\Vert} \text{timestamp} \mathbin{\Vert} \text{nonce}, \text{SECRET\_KEY})$$
  - **Rotation Frequency:** 60 seconds on the kiosk screen.
  - **Verification Window:** 360 seconds (60-second kiosk cycle + 300-second grace window to fill out form details on the student's personal phone).
- **Kiosk UI Specifications:**
  - Fullscreen tablet mode with crisp vector SVG QR code rendering.
  - High-contrast circular SVG countdown progress ring showing remaining token seconds.
  - Institutional crest and hostel name prominently displayed.
- **Security Guardrail:** Direct visits to `/login` display a "Hostel Desk QR Required" guidance view. Registration URLs without a valid cryptographic token are rejected with HTTP 403.

---

### FR-3: Multi-Resident Roommate Identity & Administrative Approval Gate
- **ID:** `FR-3.0` | **Priority:** P0 (Must Have)
- **Description:** Enable roommates sharing a dorm room to maintain distinct personal identities, while enforcing warden approval before any new account can book appliances.
- **Roommate Key Uniqueness:**
  - Composite key constraint: `(student_name, room_number)`.
  - Roommates (e.g. Rohan and Aditya in Room 214) share the same room number without overwriting credentials or booking histories.
- **Approval Workflow (Two-Tier Gate):**
  1. Student scans desk QR, completes registration form (Name, Room, Phone, Password).
  2. Account is persisted with `status: "pending"`.
  3. Sign-in attempts before approval are blocked with **HTTP 403 Forbidden** and a UI notification: *"Account pending hostel warden review."*
  4. Warden opens Operator Console (`/admin`), views `PENDING_REGISTRATION_REQUESTS` queue card showing applicant name, room, mobile number, and submission timestamp.
  5. Warden clicks **`✓ Approve Resident`** (transitions `status` to `"approved"` and stamps `approved_at`) or **`✕ Reject`**.
  6. Approved resident can immediately sign in and claim machines.

---

### FR-4: Machine Claim, Queueing & Abandoned Laundry Resolution
- **ID:** `FR-4.0` | **Priority:** P0 (Must Have)
- **Description:** Streamlined virtual reservation and conflict resolution workflows.
- **Machine Claiming:**
  - Resident taps an `available` machine $\rightarrow$ clicks `Claim Machine`.
  - Can select cycle preset (Standard Wash: 45m, Quick Wash: 25m, Heavy Duty: 60m, Drying: 45m) or custom duration.
  - Backend creates active booking record; machine status shifts immediately to `in_use`.
- **Virtual Waiting Queue:**
  - If all machines of a desired type are occupied, resident taps `Join Waitlist`.
  - FIFO queue position assigned. When an active wash concludes, the next resident in line receives a 5-minute priority claim reservation window.
- **Targeted Ping Actions (Conflict Resolution):**
  - **`🔔 Ping Occupant`:** Sends an unobtrusive digital nudge to the student who left clothes in an `idle_full` machine. Debounced to 1 ping per 5 minutes per user.
  - **`🛡️ Alert Admin`:** If clothes remain unattended for $> 15$ minutes, subsequent students can escalate to the hostel warden for physical intervention.

---

### FR-5: IoT Smart Plug Telemetry & Visual Calibration Studio
- **ID:** `FR-5.0` | **Priority:** P0 (Must Have)
- **Description:** Non-invasive, high-frequency electrical telemetry ingestion with an in-browser visual threshold tuner.
- **Telemetry Polling Engine:**
  - 1-second to 2-second background polling cycle querying Wipro/Tuya 16A smart plugs over local TCP port 6668.
  - Captures: Active Power (Watts, 0.1W scale), Line Voltage (Volts, 0.1V scale), Electric Current (mA), and Energy (kWh).
- **Socket Churn & Concurrency Resilience:**
  - **Persistent Connection Pool (`_device_pool`):** Caches open TCP sockets using `set_socketPersistent(True)` and `set_socketNODELAY(True)`, eliminating ephemeral socket teardowns and slashing latency to ~15ms.
  - **Per-Device Concurrency Lock (`asyncio.Lock`):** Serializes background polling and manual switch toggles to prevent port collisions.
  - **Adaptive Timeout Sensitivity:** 1.5s fast probe for persistent open sockets; expands to 3.5s with 2 retries on new connections.
  - **3-Miss Grace Buffer:** Requires 3 consecutive failed polling ticks before marking a plug offline, preventing UI flickering caused by 802.11 DTIM sleep wakeups.
  - **Physical NIC Binding (`BoundOutletDevice`):** Binds specifically to the local physical Wi-Fi NIC IP (`192.168.1.12`), preventing Windows multi-NIC routing metric collisions (Tailscale/Hyper-V).
- **Visual Threshold Calibration Studio (Admin UI):**
  - **6 Machine Archetype Presets:**
    1. *Top-Load Pulsator (Deep Soak)*: High motor bursts (350W–500W), periodic zero-draw soak pauses (12–18 mins).
    2. *Front-Load Inverter DD*: Variable power curves (150W–400W), gentle ramp-downs.
    3. *Front-Load Heated (Steam/Allergy)*: Sustained 2,000W+ heating element draw followed by motor agitation.
    4. *Compact Washer*: Low-power 180W agitator.
    5. *Commercial Dryer*: Continuous 1,800W–2,500W heating element and blower load.
    6. *Custom Tuning*: Manual cutoff adjustments.
  - **Interactive Drag-and-Drop SVG Chart:** Operators drag horizontal emerald (Active Running Cutoff) and amber (Soak Pause Cutoff) threshold lines directly on historical telemetry curves.
  - **⚡ Auto-Detect from Graph:** Algorithmic calculation of standby baseline wattage and soak pauses with 1-click snap-to-optimal thresholds.
  - **🧪 Simulate Test Cycle:** Injects a realistic 25-minute synthetic multi-stage wash cycle for instant algorithm testing without running physical appliances.

---

### FR-6: Privacy Masking vs. Operator Audit Guardrails
- **ID:** `FR-6.0` | **Priority:** P1 (Should Have)
- **Description:** Maintain resident privacy on public displays while ensuring accountability in administrative records.
- **Public / Student View (`/`):**
  - Machine occupant names are strictly masked: displayed as `"Occupied by Resident"` or `"In Use"`.
  - Only the active user sees their own name on their claimed machine (`"Your Active Appliance"`).
- **Operator Admin Console (`/admin`):**
  - Complete unmasked disclosure: Student Name, Room Number, Mobile Phone, Reservation Start Time, Machine ID, and historical violation log.

---

### FR-7: Multi-Tenant Institutional Branding & Localization Suite
- **ID:** `FR-7.0` | **Priority:** P1 (Should Have)
- **Description:** Allow any college or university hostel to tailor the application's visual branding and time formatting.
- **Branding Portal:**
  - **Organization Tier:** University / Institution Name, Short Code (e.g. `IITD`, `BITS`, `MIT`), and Logo (URL or local image upload).
  - **Hostel Tier:** Hostel / Hall Name (e.g. `Nilgiri Hostel`, `Block B`), Floor Location, and Hostel Crest.
  - **Live Header Preview:** Real-time side-by-side Light Mode and Dark Mode preview cards showing active header rendering as fields are edited.
  - **SVG Logo (`<AppLogo />`):** Self-contained, auto-theme adaptive SVG vector mark with isolated instance gradients (`wq-grad-[id]`).
- **Timezone Localization Engine:**
  - Configurable campus timezone (default: `Asia/Kolkata` - Indian Standard Time).
  - Universal localized conversion of UTC backend timestamps (`Z`).
  - Interactive 12-hour AM/PM vs 24-hour military clock preference toggle via `useAppTimezone()`.

---

### FR-8: Dual Database Portal & Edge-Cloud Hybrid Sync
- **ID:** `FR-8.0` | **Priority:** P2 (Nice to Have)
- **Description:** Administrative database inspection tool and resilient cloud synchronization.
- **Dual Target Switcher:** Toggle between `🖥️ Local Edge (SQLite)` and `☁️ Cloud Storage (Supabase PostgreSQL)`.
- **Read-Only Safety Guardrail:** Interactive SQL console strictly permits `SELECT`, `WITH`, `PRAGMA`, and `EXPLAIN` queries; blocks destructive statements (`DROP`, `DELETE`, `UPDATE`, `TRUNCATE`) with HTTP 400 errors.
- **Export Capabilities:** One-click JSON data export for audit logs.
- **Event-Driven Cloud Sync:** Edge background worker pushes local state changes to Cloud DB. In case of internet dropouts, pending events buffer into `cloud_sync_queue` table and replay sequentially upon reconnection.

---

## 7. Non-Functional Requirements (NFRs)

### 7.1 Performance & Latency
- **NFR-1.1 (WebSocket Broadcast):** Telemetry state changes and machine status transitions must reach connected browser clients in $< 10\text{ms}$ on local Wi-Fi.
- **NFR-1.2 (Direct Socket Query):** Local TCP queries to smart plugs over port 6668 must complete within $15\text{ms} - 35\text{ms}$ using persistent connection pooling.
- **NFR-1.3 (Page Load Time):** First Contentful Paint (FCP) must be $< 800\text{ms}$ on standard mobile 4G / campus Wi-Fi.

### 7.2 Reliability & Fault Tolerance
- **NFR-2.1 (Offline Autonomy):** The core system (sign-in, machine booking, smart plug polling, queue transitions, and admin console) must operate with 100% availability during complete campus WAN (Internet) outages.
- **NFR-2.2 (Database Concurrency):** SQLite must run in WAL mode (`PRAGMA journal_mode=WAL`) to allow simultaneous non-blocking telemetry writes and user queries.
- **NFR-2.3 (Transient Wi-Fi Resiliency):** Telemetry engine must tolerate intermittent 802.11 frame drops using the 3-miss grace buffer before declaring smart plugs offline.

### 7.3 Security & Cryptography
- **NFR-3.1 (Credential Storage):** Student passwords must be hashed using PBKDF2/SHA-256 with individual cryptographic salts.
- **NFR-3.2 (Administrative Protection):** Operator console and dangerous endpoints require the `X-Admin-PIN` header; brute-force attempts trigger progressive backoff delays.
- **NFR-3.3 (Kiosk Token Integrity):** Dynamic registration tokens must use HMAC-SHA256 signatures with millisecond-precision timestamps and random nonces to prevent replay attacks.

### 7.4 Usability, Typography & Accessibility
- **NFR-4.1 (Typography Hierarchy):** **Plus Jakarta Sans** for UI text, labels, and headings; **JetBrains Mono** with `font-variant-numeric: tabular-nums` for all telemetry readouts, wattages, voltages, and stopwatches to prevent layout jitter.
- **NFR-4.2 (Theme Parity):** 100% contrast compliance in both Dark Mode (`#0f172a` slate) and Light Mode (`#ffffff` / `#f8fafc`). Elimination of legacy low-contrast colors (e.g. `#86948a`).
- **NFR-4.3 (Mobile Responsiveness):** Full layout responsiveness—desktop utilizes a fixed left sidebar (`<aside>`), while mobile presents a clean edge-to-edge layout with top header and floating bottom pill dock.

---

## 8. Data Model & Database Architecture

```mermaid
erDiagram
    USERS ||--o{ BOOKINGS : "creates"
    USERS ||--o{ QUEUE : "waits in"
    MACHINES ||--o| SMART_PLUGS : "monitored by"
    MACHINES ||--o{ BOOKINGS : "hosts"
    MACHINES ||--o{ QUEUE : "queues"
    SMART_PLUGS ||--o{ TELEMETRY_READINGS : "generates"
    
    USERS {
        int id PK
        string student_name
        string room_number
        string phone
        string password_hash
        string status "pending | approved | rejected"
        timestamp approved_at
        timestamp created_at
    }

    MACHINES {
        int id PK
        string name
        string machine_type "washer | dryer"
        string status "available | in_use | idle_full | offline"
        int active_user_id FK
        timestamp estimated_end_at
        float motor_power_w
    }

    SMART_PLUGS {
        int id PK
        int machine_id FK "UNIQUE"
        string name
        string ip_address
        string device_id
        string local_key
        int active_cutoff_w
        int soak_cutoff_w
        int soak_debounce_s
        boolean is_online
        int consecutive_failures
    }

    TELEMETRY_READINGS {
        int id PK
        int plug_id FK
        float power_w
        float voltage_v
        float current_ma
        string source "local | cloud"
        timestamp recorded_at
    }

    BOOKINGS {
        int id PK
        int machine_id FK
        int user_id FK
        timestamp start_time
        timestamp end_time
        string status "active | completed | cancelled"
    }

    QUEUE {
        int id PK
        int machine_id FK
        int user_id FK
        int position
        timestamp joined_at
    }
```

---

## 9. Key User Journeys & Interaction Flows

### 9.1 Journey A: First-Time Resident Onboarding (Zero-Trust Kiosk)
```mermaid
sequenceDiagram
    autonumber
    actor Student as Resident Student
    participant Kiosk as Desk Tablet Kiosk
    participant Backend as FastAPI Backend
    actor Warden as Hostel Warden (Admin)

    Note over Kiosk: Displays rotating HMAC QR (60s rotation)
    Student ->> Kiosk: Scans QR code with smartphone
    Kiosk -->> Student: Opens /login?token=xyz (360s grace)
    Student ->> Backend: Submits Registration (Name, Room 214, Phone, Pass)
    Backend ->> Backend: Validates HMAC token signature
    Backend ->> Backend: Creates User (status: 'pending')
    Backend -->> Student: HTTP 201: Registration submitted. Awaiting approval.
    
    Note over Warden: Opens /admin -> Users & Settings
    Backend ->> Warden: PENDING_REGISTRATION_REQUESTS alert
    Warden ->> Backend: Clicks "✓ Approve Resident"
    Backend ->> Backend: Updates User (status: 'approved', approved_at: NOW)
    
    Student ->> Backend: Enters Room 214 + Password on /login
    Backend -->> Student: HTTP 200: Session authenticated -> Redirect to /
```

### 9.2 Journey B: Day-to-Day Laundry Cycle & Telemetry Ingestion
```mermaid
sequenceDiagram
    autonumber
    actor Student as Resident Student
    participant UI as Resident Dashboard
    participant Backend as FastAPI Backend
    participant Plug as Wipro Smart Plug (LAN)

    Student ->> UI: Checks available machines (zero stair trips)
    Student ->> UI: Selects Washer 2 -> Clicks "Claim Machine" (45m)
    UI ->> Backend: POST /api/machines/2/claim
    Backend -->> UI: Machine marked 'in_use' -> Broadcast WS
    
    Student ->> Plug: Loads clothes, powers on machine
    loop Every 2 Seconds
        Backend ->> Plug: Direct TCP port 6668 query (tinytuya)
        Plug -->> Backend: Returns 340.5W, 232.4V (latency 18ms)
        Backend ->> Backend: Compares against Active Cutoff (5W)
        Backend ->> UI: Broadcast telemetry_update over /ws
        UI ->> UI: Appends live curve point, updates live wattage meter
    end

    Note over Plug: Cycle ends -> Power drops to 0.4W (Standby)
    Backend ->> Backend: Standby duration exceeds debounce (120s)
    Backend ->> Backend: Transitions Washer 2 status: 'idle_full'
    Backend ->> UI: Broadcast machine_status_update (Washer 2 is DONE)
    UI -->> Student: Plays completion chime & triggers collection alert
```

---

## 10. Operational Tooling & Developer Utility Suite

WashQueue includes a dedicated Python CLI telemetry suite managed via `uv run`:
1. **`read_plug.py`**: Instant live plug probe with Smart Dual-Mode (automatically reads from active FastAPI WebSocket stream; falls back to direct socket if backend is stopped).
2. **`record_telemetry.py`**: High-frequency 1-second telemetry recorder streaming live terminal metrics, outputting to CSV & SQLite, and generating automated threshold calibration reports.
3. **`simulate_wash_cycle.py`**: Synthetic physics engine injecting realistic multi-stage wash curves into the database for rapid UI and algorithm testing.
4. **`tune_from_csv.py`**: Offline replay tool benchmarking debounce and threshold algorithms against recorded historical runs.
5. **`export_telemetry.py`**: Clean database export utility dumping time-series telemetry to CSV and JSON formats.

---

## 11. Release Roadmap & Milestones

```mermaid
gantt
    title WashQueue Engineering & Product Roadmap
    dateFormat  YYYY-MM
    section Phase 1 (Foundations)
    Database Schemas & SQLite Engine     :done, des1, 2026-01, 2026-02
    FastAPI Core & Repository Pattern    :done, des2, 2026-02, 2026-03
    Nuxt 4 Frontend & Tailwind UI        :done, des3, 2026-03, 2026-04
    section Phase 2 (IoT & Telemetry)
    Local Socket Polling (tinytuya 6668) :done, des4, 2026-04, 2026-05
    Persistent Connection Pooling        :done, des5, 2026-05, 2026-06
    Visual Calibration Studio            :done, des6, 2026-06, 2026-07
    section Phase 3 (Security & Trust)
    Cryptographic Desk QR Kiosk (HMAC)   :done, des7, 2026-07, 2026-08
    Student Pending Approval Workflow    :done, des8, 2026-08, 2026-09
    Institutional Branding & Timezones   :done, des9, 2026-08, 2026-09
    section Phase 4 (Future Horizons)
    Native WebPush / FCM Push Alerts     :active, des10, 2026-10, 2026-11
    Predictive Machine Failure AI        :des11, 2026-11, 2026-12
    NFC / Student RFID Tap-to-Claim      :des12, 2027-01, 2027-02
```

### 11.1 Completed Milestones Summary (v2.2.0 Baseline)
- **Milestones 1–12:** Core database schemas, FastAPI asynchronous repositories, Nuxt 4 frontend, native WebSocket engine, Tuya smart plug drivers, PIN-protected admin console, hybrid cloud sync, and dual database portal.
- **Milestones 13–18:** Minimal responsive layout, double-sharing room identity, 4-hour historical power graphs, visual calibration studio, desktop sidebar + mobile header layout, and tabular typography engine (`Plus Jakarta Sans` + `JetBrains Mono`).
- **Milestones 19–26:** Unified login portal, modular component refactoring, institutional branding portal, socket churn elimination, persistent connection pooling, per-device concurrency locking, adaptive timeout sensitivity, and SQLite WAL mode.
- **Milestones 27–29:** Universal timezone localization engine (12h/24h toggle), 1-minute rotating cryptographic QR desk kiosk, and student registration request + administrative approval workflow.

### 11.2 Future Roadmap (v2.3+ Horizons)
1. **WebPush / FCM Cloud Push Integration:** Direct push notifications to student smartphones when clothes finish, even if browser tab is closed.
2. **Multi-Hostel Fleet Aggregator:** Centralized dashboard for university directors managing laundry rooms across 10+ campus buildings.
3. **Predictive Maintenance & Fault Detection:** Algorithmic anomaly detection identifying worn motor bearings, pump clogs, or heating element failures via high-frequency electrical signatures.
4. **NFC / RFID Student Badge Tap:** Optional physical card reader addon mounted beside washing machines for instant tap-to-claim convenience.

---

## 12. Risk Assessment & Mitigation Strategies

| Risk Category | Potential Failure Mode | Severity | Likelihood | Mitigation Strategy |
| :--- | :--- | :---: | :---: | :--- |
| **Hardware** | Smart plug socket collision (port 6668 locked by mobile app) | High | Med | 15-second collision cooldown with automatic fallback to Tuya Cloud OpenAPI; per-device `asyncio.Lock`. |
| **Network** | Campus Wi-Fi AP/Client isolation blocking local LAN queries | High | Med | Automatic Tuya Cloud OpenAPI fallback; BoundOutletDevice binding to physical network adapter. |
| **Operational**| Student registers using fake details to hoard machines | Med | Low | Dynamic 60-second HMAC desk kiosk QR + mandatory warden approval gate (`status: 'pending'`). |
| **Data Integrity**| Power cut corrupts SQLite database file during wash | High | Low | SQLite Write-Ahead Logging (`PRAGMA journal_mode=WAL`) and `synchronous=NORMAL` for crash-proof persistence. |
| **Behavioral** | Students ignoring completion alerts and leaving clothes | Med | High | Targeted 2-tier escalation: `🔔 Ping Occupant` nudge followed by `🛡️ Alert Admin` warden escalation. |

---

## 13. Open Questions & Stakeholder Sign-Off

### 13.1 Open Design Questions
1. *Should we introduce an automatic penalty / cooldown timer for students who repeatedly abandon laundry for $> 60$ minutes?*  
   *Current consensus:* Keep as a warden manual review action to avoid unfair penalties during emergencies or power outages.
2. *Should smart plug physical relays be turned OFF automatically when a machine is not booked to prevent unauthorized free cycles?*  
   *Technical consideration:* Frequent 16A relay switching under high inductive loads may reduce relay contact lifespans. Recommended for testing on a dedicated pilot circuit.

### 13.2 Stakeholder Sign-Off
- **Product Management:** Approved (v2.2.0 Baseline)
- **Software Engineering:** Approved (Frontend Nuxt 4 + Backend FastAPI)
- **Campus Facilities & Operations:** Approved (Pilot deployed in Residence Hall)
- **Information Security:** Approved (HMAC-SHA256 Desk Kiosk & Read-Only SQL Guardrails)
