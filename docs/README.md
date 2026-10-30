# WashQueue Documentation Hub

Welcome to the documentation suite for **WashQueue** — the intelligent, offline-first hostel laundry management and IoT smart plug appliance.

---

## 📚 Core System & Product Documents

| Document | Purpose | Target Audience |
| :--- | :--- | :--- |
| **[`PRD.md`](PRD.md)** | Full Product Requirements Document: user personas (Resident, Warden, Electrician), operational context, non-goals, and core value proposition. | Product, Engineering, Operators |
| **[`architecture.md`](architecture.md)** | Hybrid Edge-Cloud architecture layout, local LAN autonomy, SQLite WAL persistence, sub-10ms WebSockets, and data synchronization. | Architects, Full-Stack Engineers |
| **[`milestones.md`](milestones.md)** | Chronological delivery checklist tracking all 31 milestones from database schema init to adaptive hardware resilience. | Project Leads, Developers |

---

## ⚡ IoT, Hardware & Telemetry Guides

| Document | Purpose | Target Audience |
| :--- | :--- | :--- |
| **[`smart_plug_telemetry.md`](smart_plug_telemetry.md)** | Comprehensive technical guide on Tuya 16A smart plugs: adaptive dual-tier polling (10s active / 30s idle), socket connection pooling, progressive exponential backoff, visual calibration studio, and CLI diagnostic tools. | IoT Engineers, Backend Devs |
| **[`database_portal.md`](database_portal.md)** | Guide to the Admin interactive SQL console, read-only safety guardrails, and multi-database inspection (Local SQLite & Cloud PostgreSQL). | Database Admins, Operators |
| **[`hardware_credentials_reference.example.md`](hardware_credentials_reference.example.md)** | Sanitized template for tracking verified hardware credentials, device IDs, local keys, and database quick-seed commands. | Developers, Technicians |

---

## 🔬 Durable Engineering Notes (`docs/solutions/`)

| Solution Note | Summary |
| :--- | :--- |
| **[`2026-10-30-tuya-socket-resilience-and-polling-cadence.md`](solutions/2026-10-30-tuya-socket-resilience-and-polling-cadence.md)** | Deep-dive root-cause analysis of Tuya Wi-Fi SoC lwIP socket limits, Error 905 (`ERR_OFFLINE`) vs Cloud Online state, Watchdog Timer reboots, and progressive backoff failover. |

---

## 📋 Implementation Plans Archive (`docs/plans/`)

| Plan | Summary | Status |
| :--- | :--- | :--- |
| **[`2026-10-30-database-driven-architecture.md`](plans/2026-10-30-database-driven-architecture.md)** | Decoupled credentials from `.env` to database, dynamic campus hierarchy, and salted authentication. | Executed & Verified |
| **[`2026-10-30-tuya-polling-cadence-and-resilience.md`](plans/2026-10-30-tuya-polling-cadence-and-resilience.md)** | Adaptive 10s/30s polling frequency, exponential failure backoff, and microcontroller protection. | Executed & Verified |
| **[`cloud_to_local_sync_and_booking_plan.md`](plans/cloud_to_local_sync_and_booking_plan.md)** | Zero-cost cloud sync ($0/mo), Supabase PostgreSQL row-locking RPCs, edge daemon outbound polling, and hardware-gated electricity interlock. | Executed & Verified |

---

## 💻 Developer Readmes in Codebase

* **[`README.md`](../README.md)**: Main repository overview, feature highlights, and fast setup guide using `uv` and Docker.
* **[`backend/scripts/README.md`](../backend/scripts/README.md)**: Command-line reference for live telemetry recording, offline CSV tuning, database maintenance, and hardware simulation.
* **[`frontend/README.md`](../frontend/README.md)**: Nuxt 4 client application architecture, component hierarchy, composables, and theme system.
