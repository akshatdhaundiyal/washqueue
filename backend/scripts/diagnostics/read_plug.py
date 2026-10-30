import os
import sys
import json
import urllib.request
import asyncio
from dotenv import load_dotenv

# Load configuration from .env (three levels up from backend/scripts/diagnostics/)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(BASE_DIR, ".env"))
sys.path.insert(0, BASE_DIR)

from app.smart_plug_providers.tuya_local import TuyaLocalProvider

DEVICE_ID = os.getenv("TUYA_DEVICE_ID")
IP_ADDRESS = os.getenv("TUYA_DEVICE_IP")
LOCAL_KEY = os.getenv("TUYA_LOCAL_KEY")
VERSION = os.getenv("TUYA_VERSION", "3.3")

# Fallback: retrieve registered smart plug from the local database if not in .env
if not all([DEVICE_ID, IP_ADDRESS, LOCAL_KEY]):
    import sqlite3
    db_file = os.path.join(BASE_DIR, "washqueue.db")
    if os.path.exists(db_file):
        try:
            conn = sqlite3.connect(db_file)
            c = conn.cursor()
            c.execute("SELECT device_id, ip_address, local_key, protocol_version, name FROM smart_plugs LIMIT 1")
            row = c.fetchone()
            if row:
                DEVICE_ID = DEVICE_ID or row[0]
                IP_ADDRESS = IP_ADDRESS or row[1]
                LOCAL_KEY = LOCAL_KEY or row[2]
                VERSION = os.getenv("TUYA_VERSION") or (row[3] or "3.3")
                print(f"[*] Resolved plug '{row[4]}' from database: {DEVICE_ID} ({IP_ADDRESS})")
            conn.close()
        except Exception as e:
            print(f"[!] Warning reading database: {e}")

if not all([DEVICE_ID, IP_ADDRESS, LOCAL_KEY]):
    print("[-] Error: No smart plug found in database or .env.")
    print("[-] See docs/hardware_credentials_reference.md for plug credentials and onboarding instructions.")
    exit(1)

def check_backend_running():
    """Checks if the WashQueue FastAPI backend is running locally."""
    try:
        admin_pin = os.getenv("ADMIN_PIN", "")
        headers = {"User-Agent": "WashQueue-CLI"}
        if admin_pin:
            headers["X-Admin-PIN"] = admin_pin
        req = urllib.request.Request(
            "http://127.0.0.1:8000/api/smart-plugs",
            headers=headers
        )
        with urllib.request.urlopen(req, timeout=1.0) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode())
                return data
    except Exception:
        pass
    return None

async def main():
    print("=" * 60)
    print("  WashQueue Smart Plug Diagnostic Tool (Smart Dual-Mode)")
    print("=" * 60)
    print(f"Target Device ID: {DEVICE_ID}")
    print(f"Target IP:        {IP_ADDRESS}\n")

    # 1. Check if backend is active to avoid port 6668 collision
    backend_plugs = check_backend_running()
    if backend_plugs is not None:
        print("[*] Detected active WashQueue backend at http://127.0.0.1:8000")
        print("[*] Reading telemetry directly through backend API (zero port 6668 collision)...")
        matching = next((p for p in backend_plugs if p.get("device_id") == DEVICE_ID), None)
        if matching:
            print(f"Plug Name:     {matching.get('name')}")
            print(f"Online Status: {'ONLINE' if matching.get('is_online') else 'OFFLINE'}")
            print(f"Power:         {matching.get('power_w', 0.0)} W")
            print(f"Voltage:       {matching.get('voltage_v', 0.0)} V")
            print(f"Current:       {matching.get('current_ma', 0.0)} mA")
            print(f"Switch State:  {'ON' if matching.get('switch_on') else 'OFF'}")
            print(f"Telemetry Src: {matching.get('source', 'local')}")
            print("\n[+] Read successfully from backend without socket collisions.")
            return
        else:
            print(f"[-] Device {DEVICE_ID} not registered in backend database. Falling back to direct socket...")

    # 2. Standalone mode: Direct query using TuyaLocalProvider
    print("[*] Running standalone direct query via TuyaLocalProvider...")
    provider = TuyaLocalProvider()
    reading = await provider.get_telemetry(
        device_id=DEVICE_ID,
        local_key=LOCAL_KEY,
        ip_address=IP_ADDRESS,
        protocol_version=VERSION
    )

    if reading.raw_dps and "error" not in reading.raw_dps:
        print("\n[+] Telemetry Received:")
        print(f"Power:         {reading.power_w or 0.0} W")
        print(f"Voltage:       {reading.voltage_v or 0.0} V")
        print(f"Current:       {reading.current_ma or 0.0} mA")
        print(f"Switch State:  {'ON' if reading.switch_on else 'OFF'}")
        print(f"Telemetry Src: {reading.source}")
        print(f"Raw DPS:       {reading.raw_dps}")
    else:
        print(f"\n[-] Query returned error: {reading.raw_dps}")

if __name__ == "__main__":
    asyncio.run(main())
