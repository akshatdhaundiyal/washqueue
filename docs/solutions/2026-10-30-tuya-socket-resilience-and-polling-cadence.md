# Durable Solution Note: Tuya Smart Plug Socket Resilience & Adaptive Polling Cadence

**Date**: 2026-10-30  
**Affected Subsystem**: `backend/app/smart_plug_providers/tuya_local.py`, `backend/app/telemetry_service.py`  
**Tags**: `#iot #tuya #networking #socket-exhaustion #freertos #lwip`

---

## 1. Problem Statement & Symptoms

During live hardware testing of a 16A Smart Plug (`egzqvwetxozt5dqo` / DSP1160 class):
1. The plug intermittently threw `Network Error: Device Unreachable (Err: 905)` in backend logs while concurrently showing `Online` in the Tuya IoT Developer Console and Smart Life mobile app.
2. In high-frequency polling configurations (`TELEMETRY_POLL_INTERVAL <= 2s`), the physical smart plug would intermittently freeze its local socket daemon, drop Wi-Fi connectivity, or perform an unprompted Watchdog Timer (WDT) hardware reboot.
3. Rapid 15-second local socket retry loops caused severe log pollution and prevented the microcontroller's socket stack from recovering.

---

## 2. Hardware & Protocol Root Causes

### A. The Single Local TCP Session Constraint
Tuya Wi-Fi microcontrollers (e.g. Beken BK7231N, Realtek RTL8710BN, ESP8266) execute FreeRTOS with a constrained lightweight TCP/IP stack (`lwIP`) allocating only ~60–80 KB of dynamic heap. 

The vendor firmware enforces a strict limit: **exactly ONE concurrent local TCP client on port 6668**.
- If a mobile phone with the Tuya Smart or Smart Life app is open on the same Wi-Fi, the app maintains an active session, causing the plug to reject all incoming TCP `SYN` packets from the server with `Err 905`.
- If an ephemeral socket is opened and closed every 1–2 seconds, the socket lingers in `TIME_WAIT` (up to 30–60 seconds). Microcontrollers quickly run out of TCP Control Blocks (TCBs), dropping subsequent connections.

### B. Outbound Cloud MQTT vs. Inbound Local TCP
The paradox of a device being "Online in Cloud" but "Unreachable Locally":
- **Outbound MQTT (`m1.tuyain.com:8883`)**: The plug initiates an outbound TLS connection to Tuya Cloud. NAT firewalls permit outbound traffic, maintaining the cloud heartbeat.
- **Inbound Local TCP (`192.168.1.x:6668`)**: The server initiates an inbound connection across the LAN. This fails if:
  1. The Wi-Fi router enforces **AP / Client Isolation** between 2.4 GHz IoT devices and 5 GHz server/laptop interfaces.
  2. The local IP drifted due to DHCP renewal.
  3. The plug's local lwIP daemon crashed while the background MQTT thread remained alive.

### C. Watchdog Timer (WDT) Reboots Under High Polling
Rapid socket queries keep the MCU running at 100% duty cycle, preventing low-power sleep modes. If the socket daemon blocks on a read or fails to yield within the FreeRTOS scheduling window, the hardware Watchdog Timer triggers an automatic reboot to clear the hang.

### D. Tuya Fault Code Interpretation
Live querying of product schema `egzqvwetxozt5dqo` revealed that `fault` is a Bitmap data point:
```json
{"label": ["ov_cr", "ov_vol", "ov_pwr", "ls_cr", "ls_vol", "ls_pow"]}
```
- Bit 0 (`1` = $2^0$): `ov_cr` (Over-Current Trip Protection)
- Bit 1 (`2` = $2^1$): `ov_vol` (Over-Voltage Trip Protection)
- Bit 2 (`4` = $2^2$): `ov_pwr` (Over-Power Trip Protection)

A reading of `fault: 1` confirms the plug's internal over-current protection was previously tripped by high load (e.g. a geyser or heavy motor surge).

---

## 3. Engineering Solution & Implementation

### A. Adaptive Dual-Tier Polling Cadence
Instead of polling all plugs at a uniform, rapid frequency, polling is keyed to washing machine state:
- **Active Cycle (`machine.status == "in_use"`)**: **10 seconds**. WashQueue uses a 120-second soak debounce window (`debounce_seconds = 120`); 10 seconds provides 12 distinct data points during soak pauses, delivering pinpoint accuracy with zero MCU strain.
- **Idle / Standby (`available` or `idle_full`)**: **30 seconds**. When machines are powered off or awaiting unloading, 30-second heartbeats reduce Wi-Fi duty cycle, prevent internal heating, and conserve MCU heap.

```python
# backend/app/telemetry_service.py
interval_sec = 30.0
if plug.machine_id:
    m_res = await db.execute(select(Machine.status).where(Machine.id == plug.machine_id))
    m_status = m_res.scalar_one_or_none()
    if m_status == "in_use":
        interval_sec = 10.0

last_poll = _last_poll_timestamps.get(plug_id_str)
if last_poll is not None and (now_utc - last_poll).total_seconds() < interval_sec:
    continue  # Skip tick to protect microcontroller
```

### B. Progressive Exponential Failure Backoff
When a local socket query fails (e.g. due to mobile app conflict or AP isolation):
1. **Exponential Cooldown**:
   $$\text{Cooldown} = \min(300\text{s}, 30\text{s} \times 2^{\min(\text{failures} - 1, 3)})$$
   - Failure 1: 30s
   - Failure 2: 60s
   - Failure 3: 120s
   - Failure 4+: 240s (capped at 300s)
2. **Cloud Fallback Failover**: During cooldown, telemetry requests route directly to Tuya Cloud OpenAPI (`cloud.getstatus(device_id)`), providing uninterrupted live data.
3. **Log Throttling**: Failures after the 2nd attempt are downgraded from `WARNING` to `DEBUG`.
4. **Auto-Reset**: Any successful local socket response immediately resets the failure counter to 0.

---

## 4. Invariants for Future Developers

1. **Never poll Tuya Wi-Fi plugs faster than 10 seconds**: Aggressive polling (<5s) will inevitably exhaust lwIP socket descriptors and cause hardware reboots.
2. **Database is the sole source of truth for hardware credentials**: Do not store device IDs, local encryption keys, or device IPs in `.env`. Store them in the SQLite `smart_plugs` table. Keep local reference documents in `docs/hardware_credentials_reference.md` (git-ignored).
3. **Always serialize local socket access via per-device locks**: Never allow concurrent tasks in the asyncio event loop to query or switch the same physical device ID simultaneously.
