# Hardware Credentials & Setup Reference (Example Template)

> **Note**: This is an example template with placeholder tokens. Copy this file to `hardware_credentials_reference.md` (which is git-ignored) and fill in your real hardware IDs, keys, and Tuya API secrets.

---

## 1. Environment Infrastructure (`.env`)

These are the only variables that belong in `.env` and `backend/.env`. Specific hardware plugs and admin PINs belong in the database.

```env
# Database & App Configuration
DATABASE_URL=sqlite+aiosqlite:///./washqueue.db
TELEMETRY_POLL_INTERVAL=2

# Tuya Cloud API & Gateway Configuration
TUYA_ACCESS_ID=your_tuya_access_id
TUYA_ACCESS_SECRET=your_tuya_access_secret
TUYA_REGION=in
TUYA_CLOUD_TIME_OFFSET_SECONDS=0
```

---

## 2. Hardware Plug Credentials Template

### Primary 16A Smart Plug
- **Name**: `Geyser / Washing Machine (16A Smart Plug)`
- **Device ID**: `your_20_digit_device_id`
- **Local Encryption Key**: `your_16_char_local_key`
- **Current Local IP**: `192.168.1.x`
- **MAC Address**: `xx:xx:xx:xx:xx:xx`
- **Protocol Version**: `3.3`
- **Category**: `cz` (16A Socket / Smart Plug)

---

## 3. Database Quick-Seed Script

```bash
python -c "import sqlite3, uuid; conn = sqlite3.connect('backend/washqueue.db'); c = conn.cursor(); c.execute('INSERT OR REPLACE INTO smart_plugs (id, name, device_id, ip_address, local_key, protocol_version, provider, is_online) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', (uuid.uuid4().hex, 'My Smart Plug', 'DEVICE_ID', 'IP_ADDRESS', 'LOCAL_KEY', '3.3', 'tuya_local', 1)); conn.commit(); conn.close(); print('[+] Plug seeded.')"
```

