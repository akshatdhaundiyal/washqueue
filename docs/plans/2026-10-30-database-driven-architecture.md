# Final Implementation Plan: 100% Database-Driven Architecture & Real-Time Smart Plug Telemetry

**Date**: 2026-10-30  
**Status**: Executed & Verified  
**Tags**: `#architecture #database #security #telemetry`

---

## Goal Description
Transform WashQueue from relying on hardcoded defaults (fallbacks, static campus directories, default PINs, static seeds, and hardcoded smart plug credentials) into a **purely database-driven architecture**.

All 6 architectural decisions have been resolved and agreed upon via `/grill-me`:
1. **Cold-Start Setup:** When the database is blank, a clean First-Run Setup Wizard in the UI guides the operator to initialize the Institution name, create the first Hostel, and set a secure Admin PIN.
2. **Campus Directory:** Dynamic 3-tier hierarchy in the database: `Institutions` -> `Colleges/Units` -> `Hostels`, managed via the Admin UI, replacing the hardcoded `campusDirectory.ts`.
3. **Admin & Resident Authentication:** Cryptographically salted hashing (PBKDF2-HMAC-SHA256 with individual salts) stored in the database. Zero plain-text PINs in `.env` or code.
4. **Smart Plug Telemetry & Edge Bridge:** Real-time dynamic polling. When a plug is added or edited in the UI, it is polled immediately, connected Edge Bridge daemons are instantly notified via WebSocket (`provision_plugs`), and telemetry is logged every 2s (configurable).
5. **Dual-Tier Telemetry Retention:** Retain high-resolution 2-second samples for 48 hours for live graphs and calibration, and automatically aggregate older readings into hourly summaries (`hourly_telemetry_aggregates`) for long-term historical reporting.
6. **Git Hygiene & Clean Database:** `backend/washqueue.db` has already been purged of all dummy data and 13,663 test readings. Untrack and remove `.db.bak`, `.db.corrupt`, and telemetry CSVs from Git tracking (`git rm --cached`).

---

## Current Architecture vs. Target Architecture

```mermaid
flowchart TD
    subgraph UI_Layer["Frontend & UI (Nuxt 3 / Vue)"]
        WIZ["First-Run Setup Wizard (/setup or /admin)"]
        PIN["Admin Unlock (Verifies Salted Hash against DB)"]
        MODAL["Register / Edit Smart Plug Modal"]
        DIR_UI["Dynamic Campus Hierarchy Dropdowns"]
        LIVE_CHART["Live Power Graphs (Last 48h High-Res)"]
    end

    subgraph Backend_Engine["FastAPI Backend Engine"]
        AUTH_ROUTER["Auth & Campus Directory Router"]
        PLUG_ROUTER["Smart Plugs API Router"]
        BRIDGE["Edge Bridge Manager (WebSocket)"]
        POLL_WORKER["Telemetry Polling Worker (2s Loop)"]
        PRUNE_WORKER["Telemetry Aggregation & Pruning Worker"]
    end

    subgraph Database_Layer["Database (SQLite / PostgreSQL)"]
        INST[("institutions Table")]
        COL[("colleges Table")]
        HOSTEL[("hostels Table")]
        USERS[("users Table (Hashed Passwords)")]
        SETTINGS[("system_settings Table (Hashed PIN, Durations, Config)")]
        PLUGS[("smart_plugs Table")]
        RAW_TEL[("telemetry_readings Table (48h Window)")]
        AGGR_TEL[("hourly_telemetry_aggregates Table (Long-term)")]
    end

    WIZ -->|"Initialize Setup"| SETTINGS
    WIZ -->|"Create First Hostel"| HOSTEL
    MODAL -->|"Save Plug Config"| PLUG_ROUTER
    PLUG_ROUTER -->|"Persist Plug"| PLUGS
    PLUG_ROUTER -->|"Instant Edge Push"| BRIDGE
    
    POLL_WORKER -->|"Query Active Plugs"| PLUGS
    POLL_WORKER -->|"Log 2s Telemetry"| RAW_TEL
    PRUNE_WORKER -->|"Aggregate >48h Readings"| AGGR_TEL
    PRUNE_WORKER -->|"Purge Raw >48h"| RAW_TEL

    DIR_UI -->|"Fetch Dynamic Campus Tree"| AUTH_ROUTER
    AUTH_ROUTER -->|"Query"| INST
    AUTH_ROUTER -->|"Query"| COL
    AUTH_ROUTER -->|"Query"| HOSTEL
```

---

## Detailed Component Plan

### Component 1: Database Models & Schema Extensions

#### [`backend/app/models.py`](file:///d:/lab/projects/washqueue/backend/app/models.py)
* Add `Institution` and `College` models:
  ```python
  class Institution(Base):
      __tablename__ = "institutions"
      id = Column(String, primary_key=True)
      name = Column(String, nullable=False, unique=True)
      short_name = Column(String, nullable=True)
      created_at = Column(UTCDateTime, nullable=False, server_default=func.now())
      colleges = relationship("College", back_populates="institution", cascade="all, delete-orphan")

  class College(Base):
      __tablename__ = "colleges"
      id = Column(String, primary_key=True)
      institution_id = Column(String, ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False)
      name = Column(String, nullable=False)
      created_at = Column(UTCDateTime, nullable=False, server_default=func.now())
      institution = relationship("Institution", back_populates="colleges")
      hostels = relationship("Hostel", back_populates="college")
  ```
* Update `Hostel` model to reference `college_id` optionally.
* Add `HourlyTelemetryAggregate` model:
  ```python
  class HourlyTelemetryAggregate(Base):
      __tablename__ = "hourly_telemetry_aggregates"
      id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
      plug_id = Column(Uuid(as_uuid=True), ForeignKey("smart_plugs.id", ondelete="CASCADE"), nullable=False)
      hour_start = Column(UTCDateTime, nullable=False, index=True)
      peak_power_w = Column(Float, nullable=False)
      avg_power_w = Column(Float, nullable=False)
      total_energy_kwh = Column(Float, nullable=False)
      samples_count = Column(Integer, nullable=False)
  ```

#### [`backend/app/database.py`](file:///d:/lab/projects/washqueue/backend/app/database.py)
* Remove the hardcoded SQL: `UPDATE machines SET hostel_id = 'block-b' WHERE hostel_id IS NULL`.
* Make migrations clean and non-opinionated.

---

### Component 2: Backend Security & Dynamic Setup Wizard

#### [`backend/app/config.py`](file:///d:/lab/projects/washqueue/backend/app/config.py)
* Remove hardcoded defaults:
  * Remove `default="1234"` for `admin_pin` (PIN is managed exclusively via the database).
  * Remove `default="washqueue-edge-secret-2026"` for `edge_bridge_token` (generate a secure random token or load from DB).
  * Remove `default="block-b"` and `default="Asia/Kolkata"`.

#### [`backend/app/main.py`](file:///d:/lab/projects/washqueue/backend/app/main.py)
* Remove all hardcoded seeds:
  * Delete hardcoded Tuya device fallback (`d7fa4d27...`, `X@iLAIv...`).
  * Delete hardcoded admin account seeding (`aaaaaaaa-...`).
  * Delete hardcoded `"block-b"` and `"Block B • Aryabhatta Hall"` seeding.
* On startup, if `system_settings` or `hostels` are empty, system enters `setup_required` state.
* Add setup status endpoint `GET /api/system/setup-status` returning:
  `{"setup_required": true/false}`.
* Add first-run setup endpoint `POST /api/system/setup` to configure:
  - Admin PIN (saved as PBKDF2 salted hash in `system_settings`)
  - Initial Institution name & code
  - Initial Hostel name & code

#### [`backend/app/routers/auth.py`](file:///d:/lab/projects/washqueue/backend/app/routers/auth.py)
* Implement cryptographically secure password hashing:
  ```python
  import hashlib, secrets

  def hash_credential(password: str, salt: str = None) -> tuple[str, str]:
      if not salt:
          salt = secrets.token_hex(16)
      derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
      return derived.hex(), salt
  ```
* Provide dynamic `/api/auth/campus-directory` endpoint reading institutions, colleges, and hostels directly from the database.
* Remove hardcoded `"Apex Institute of Technology"`, `"School of Engineering & Technology"`, and `"@hostel.internal"`.

---

### Component 3: Real-Time Smart Plug Telemetry, Edge Bridge Push & Pruning

#### [`backend/app/routers/smart_plugs.py`](file:///d:/lab/projects/washqueue/backend/app/routers/smart_plugs.py)
* In `create_smart_plug` and `update_smart_plug`:
  * Save plug to database.
  * Trigger immediate poll so telemetry starts logging within 0.1s.
  * Push re-provisioning packet (`provision_plugs`) to all active Edge Bridge WebSocket connections.

#### [`backend/app/telemetry_service.py`](file:///d:/lab/projects/washqueue/backend/app/telemetry_service.py)
* Ensure `start_telemetry_polling_loop` dynamically polls all active smart plugs in the database.
* Add background retention worker `start_telemetry_pruning_worker()`:
  - Runs once every hour.
  - Queries `telemetry_readings` older than 48 hours.
  - Groups them by plug and hour to calculate peak watts, average watts, and energy, saving records to `hourly_telemetry_aggregates`.
  - Deletes raw readings older than 48 hours to prevent database bloat.

#### [`backend/app/routers/machines.py`](file:///d:/lab/projects/washqueue/backend/app/routers/machines.py)
* Remove hardcoded `45` minutes booking duration. Load `default_booking_duration_minutes` from `system_settings` (stored in DB).
* Remove hardcoded fallback `hostel_id = "block-b"`.

---

### Component 4: Frontend First-Run Setup & Dynamic Campus Tree

#### Removed `frontend/app/data/campusDirectory.ts`
* Permanently removed static file.

#### [`frontend/app/components/admin/settings/SetupWizardModal.vue`](file:///d:/lab/projects/washqueue/frontend/app/components/admin/settings/SetupWizardModal.vue)
* First-run UI modal shown when `GET /api/system/setup-status` indicates `setup_required: true`.
* Allows operator to set the initial Institution Name, first Hostel Name, and create the Admin Security PIN.

#### [`frontend/app/composables/useHostelBranding.ts`](file:///d:/lab/projects/washqueue/frontend/app/composables/useHostelBranding.ts)
* Remove all hardcoded initial values.
* Fetch branding and available hostels dynamically on app initialization from `/api/auth/branding` and `/api/auth/hostels`.

---

### Component 5: Git Hygiene & Repository Cleanup

* Purged corrupt DB backups and CSV dumps from Git index.
* Updated `.gitignore` to strictly ignore `*.db`, `*.db.bak`, `*.db.corrupt*`, `backend/telemetry_logs/*.csv`.

---

## Verification Summary

1. **Bridge Protocol Test**: Verified dynamic WebSocket push on plug provisioning.
2. **Auth & Campus Directory Test**: Verified dynamic database-backed institutions and hostels.
3. **Socket Resilience Test**: Verified multi-socket and concurrency handling.
4. **Codebase Zero-Hardcode Audit**: Verified 0 hardcoded credentials or defaults remain in production logic.
