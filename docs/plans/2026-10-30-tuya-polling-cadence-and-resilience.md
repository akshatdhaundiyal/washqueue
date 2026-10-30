# Implementation Plan: Tuya Smart Plug Polling Frequency & Hardware Resilience

**Date**: 2026-10-30  
**Status**: Executed & Verified  
**Tags**: `#iot #tuya #networking #socket-resilience #hardware`

---

## Goal Description
Conduct deep hardware and protocol research on the registered 16A Smart Plug (`egzqvwetxozt5dqo` / DSP1160) to eliminate microcontroller lockups and unprompted reboots caused by high-frequency socket polling. Establish optimal, adaptive polling frequencies (Active vs. Idle), implement exponential failure backoff to resolve persistent `Error 905 (Device Unreachable)` log spam, and provide a seamless hybrid fallback architecture.

---

## 1. Hardware & Protocol Deep Research Findings

### 1.1 Device Hardware Profile
From our live queries against the Tuya Developer API and local device dumps:
- **Product ID**: `egzqvwetxozt5dqo` (Model: DSP1160 / 16A High-Power Smart Socket)
- **Category**: `cz` (Socket / Smart Plug)
- **Microcontroller & Architecture**: Tuya Wi-Fi SoC (Beken BK7231N or Realtek RTL8710BN), single-core 32-bit RISC running FreeRTOS with lightweight TCP/IP stack (`lwIP`).
- **RAM Constraint**: Only ~60–80 KB of dynamic heap memory available for the OS and network buffers.
- **Active Fault Code**: Telemetry from Tuya Cloud reveals `fault: 1`. In Tuya's standard bitmap schema (`["ov_cr", "ov_vol", "ov_pwr", "ls_cr", "ls_vol", "ls_pow"]`), Bit 0 (`1`) denotes **Over-Current (`ov_cr`) Protection Trip**. The internal relay or current sensing IC has tripped safety limits previously.

### 1.2 Microcontroller lwIP Socket Exhaustion & Watchdog Reboots
1. **Single Local TCP Socket Limit**:
   Tuya Wi-Fi firmware allocates **only one concurrent local TCP connection** on port 6668/6667.
2. **The 2-Second Polling Penalty**:
   The legacy configuration (`TELEMETRY_POLL_INTERVAL=2` in `.env`) queried the plug every 2 seconds. When an embedded Wi-Fi chip is bombarded with rapid TCP queries:
   - Microcontroller CPU is pinned at 100% duty cycle, preventing low-power sleep modes.
   - When a socket connection drops or encounters latency, lwIP holds the connection in `TIME_WAIT` or `CLOSE_WAIT` for up to 30–60 seconds.
   - With all TCP Control Blocks (TCBs) exhausted, incoming connection packets are rejected (`ERR_OFFLINE` / Error 905).
   - If the local control thread fails to yield within the FreeRTOS scheduling window, the hardware **Watchdog Timer (WDT)** triggers an involuntary system reboot.

### 1.3 Why the Device Throws Error 905 While Showing "Online"
- **Outbound Cloud MQTT vs. Inbound Local TCP**:
  - The plug maintains a persistent **outbound** TLS connection to Tuya Cloud (`m1.tuyain.com:8883`). Because the connection is outbound from the plug to the internet, NAT routers allow it, so the Tuya Developer Console and Smart Life mobile app report the device as `Online`.
  - Conversely, local polling requires an **inbound** TCP connection from your computer to `192.168.1.20:6668`.
- **Primary Root Causes of Local Unreachability**:
  1. **Router AP / Wireless Client Isolation**: Dual-band consumer routers often block direct LAN communication between 5GHz devices (laptop) and 2.4GHz devices (smart plug).
  2. **DHCP IP Address Drift**: The plug or router may have assigned a different IP than `192.168.1.20`.
  3. **Mobile App Lockout**: Opening the Smart Life / Tuya app on a phone on the same Wi-Fi network claims the plug's single local session slot, instantly rejecting any backend connection attempt with Error 905.
  4. **Aggressive Cooldown Loop**: The legacy `_collision_cooldown` in `tuya_local.py` expired after only 15 seconds. Every 15 seconds, the worker retried local TCP, immediately failed, logged a warning, and fell back to cloud, repeating indefinitely.

---

## 2. Implemented Polling Frequencies

Based on empirical standards from Home Assistant (`localtuya` / `tuya-local`) and washing machine physics:

| Machine State | Power / Activity | Implemented Interval | Rationale |
| :--- | :--- | :--- | :--- |
| **Idle / Available** | Power < 5W or Switch OFF | **30 seconds** | Machine is not running. 30s provides fresh heartbeat telemetry with near-zero load on the microcontroller. |
| **Active Wash Cycle** | Power $\ge$ 10W (Motor running) | **10 seconds** | WashQueue uses a 120-second soak debounce window (`debounce_seconds = 120`). A 10s poll provides 12 distinct sample points during soak detection, giving pinpoint accuracy without stressing the MCU. |
| **Local Failure / Cooldown** | Error 905 or Timeout | **Exponential Backoff** (30s $\rightarrow$ 60s $\rightarrow$ 120s $\rightarrow$ 240s) | Prevents hammer-looping an unreachable local socket. Seamlessly uses Tuya Cloud API fallback while in backoff. |

---

## 3. Implemented Code Changes

### Component 1: Configuration & Environment Defaults
- **`.env` & `backend/.env`**: Updated `TELEMETRY_POLL_INTERVAL=10`.
- **`backend/app/config.py`**: Updated default `telemetry_poll_interval: int = Field(default=10, alias="TELEMETRY_POLL_INTERVAL")`.

### Component 2: Provider Resilience & Exponential Backoff
- **`backend/app/smart_plug_providers/tuya_local.py`**:
  - Replaced fixed 15-second cooldown with progressive backoff (30s $\rightarrow$ 60s $\rightarrow$ 120s $\rightarrow$ 240s, max 300s).
  - Reset backoff on any successful local socket query.
  - Throttled repetitive error logs to `DEBUG`.

### Component 3: Adaptive Polling in Telemetry Service
- **`backend/app/telemetry_service.py`**:
  - State-aware per-plug polling check (10s active in-use / 30s idle).
  - Background worker loop tick set to 5s.

```mermaid
flowchart TD
    Start([Polling Loop Tick]) --> FetchPlugs[Fetch Registered Plugs from DB]
    FetchPlugs --> CheckState{Machine Status?}
    CheckState -->|in_use| ActivePoll[Active Interval: 10s]
    CheckState -->|available / idle_full| IdlePoll[Idle Interval: 30s]
    ActivePoll --> CheckCooldown{In Failure Cooldown?}
    IdlePoll --> CheckCooldown
    CheckCooldown -->|Yes| CloudFallback[Query Tuya Cloud API]
    CheckCooldown -->|No| TryLocal[Attempt Local TCP Socket]
    TryLocal -->|Success| RecordLocal[Record Telemetry Source=local & Reset Backoff]
    TryLocal -->|Error 905 / Timeout| ApplyBackoff[Increment Backoff 30s -> 60s -> 120s -> 240s]
    ApplyBackoff --> CloudFallback
    CloudFallback --> RecordCloud[Record Telemetry Source=cloud]
    RecordLocal --> Broadcast[Broadcast WebSocket to Dashboard]
    RecordCloud --> Broadcast
```

---

## 4. Verification Summary
1. All 7 socket resilience tests in `backend/tests/test_socket_resilience.py` passed.
2. Verified live smart plug telemetry reading via `backend/scripts/diagnostics/read_plug.py` with zero socket collisions and clean cloud fallback.
