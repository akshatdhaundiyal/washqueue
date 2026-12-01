import asyncio
import datetime
import json
import logging
import os
import sys
from typing import Dict, List, Any, Optional

import websockets

import tinytuya

import httpx

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [washqueue-edge] %(message)s"
)
logger = logging.getLogger("washqueue-edge")

CLOUD_BRIDGE_URL = os.getenv("CLOUD_BRIDGE_URL", "")
HOSTEL_ID = os.getenv("HOSTEL_ID", "")
EDGE_BRIDGE_TOKEN = os.getenv("EDGE_BRIDGE_TOKEN", "")
START_GRACE_MINUTES = 15
POLL_INTERVAL_SECONDS = float(os.getenv("POLL_INTERVAL_SECONDS", "2.0"))
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY") or os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_ANON_KEY") or ""

class LocalEdgeAgent:
    def __init__(
        self,
        hostel_id: Optional[str] = None,
        token: Optional[str] = None,
        cloud_bridge_url: Optional[str] = None,
        supabase_url: Optional[str] = None,
        supabase_key: Optional[str] = None
    ):
        self.hostel_id = hostel_id or HOSTEL_ID or "default_hostel"
        self.token = token or EDGE_BRIDGE_TOKEN or ""
        self.cloud_bridge_url = cloud_bridge_url or CLOUD_BRIDGE_URL
        self.supabase_url = supabase_url or SUPABASE_URL
        self.supabase_key = supabase_key or SUPABASE_KEY

        self.cloud_url = f"{self.cloud_bridge_url}?hostel_id={self.hostel_id}&token={self.token}" if self.cloud_bridge_url else ""
        self.plugs: List[Dict[str, Any]] = []
        # Current local state: machine_id -> {"status": ..., "power_w": ..., "voltage_v": ..., ...}
        self.machine_states: Dict[str, Dict[str, Any]] = {}
        # Low power timers for soak debounce: machine_id -> datetime
        self.low_power_trackers: Dict[str, datetime.datetime] = {}
        # Active bookings / grace window tracking: machine_id -> dict
        self.pending_claims: Dict[str, Dict[str, Any]] = {}
        # Throttled telemetry tracking: machine_id -> datetime
        self.last_telemetry_sync: Dict[str, datetime.datetime] = {}
        self.ws = None
        self.is_running = True

    async def load_local_plugs(self) -> List[Dict[str, Any]]:
        """Loads plug configurations from local SQLite DB, Supabase REST, or devices.json."""
        # 1. Try local SQLite DB
        try:
            from app.database import async_session
            from app.models import SmartPlug, Machine
            from sqlalchemy import select

            async with async_session() as db:
                stmt = select(SmartPlug, Machine).join(Machine, SmartPlug.machine_id == Machine.id, isouter=True)
                if self.hostel_id and self.hostel_id != "default_hostel":
                    stmt = stmt.where((Machine.hostel_id == self.hostel_id) | (SmartPlug.machine_id.is_(None)))
                res = await db.execute(stmt)
                rows = res.all()
                if rows:
                    plugs_data = []
                    for plug, machine in rows:
                        plugs_data.append({
                            "plug_id": str(plug.id),
                            "machine_id": str(machine.id) if machine else None,
                            "machine_name": machine.name if machine else "Machine",
                            "device_id": plug.device_id,
                            "local_key": plug.local_key,
                            "ip_address": plug.ip_address,
                            "protocol_version": plug.protocol_version or "3.3",
                            "power_threshold_running": plug.power_threshold_running or 10.0,
                            "power_threshold_idle": plug.power_threshold_idle or 5.0,
                            "debounce_seconds": plug.debounce_seconds or 120
                        })
                    logger.info(f"Loaded {len(plugs_data)} plugs from local database.")
                    return plugs_data
        except Exception as e:
            logger.debug(f"Could not load plugs from local DB: {e}")

        # 2. Try Supabase REST if configured
        if self.supabase_url and self.supabase_key and httpx:
            try:
                headers = {
                    "apikey": self.supabase_key,
                    "Authorization": f"Bearer {self.supabase_key}",
                }
                async with httpx.AsyncClient(timeout=5.0) as client:
                    resp = await client.get(
                        f"{self.supabase_url.rstrip('/')}/rest/v1/smart_plugs?select=*,machines(id,name,status)",
                        headers=headers
                    )
                    if resp.is_success:
                        items = resp.json()
                        plugs_data = []
                        for p in items:
                            m = p.get("machines") or {}
                            plugs_data.append({
                                "plug_id": p.get("id"),
                                "machine_id": m.get("id") or p.get("machine_id"),
                                "machine_name": m.get("name") or p.get("name") or "Machine",
                                "device_id": p.get("device_id"),
                                "local_key": p.get("local_key"),
                                "ip_address": p.get("ip_address"),
                                "protocol_version": p.get("protocol_version") or "3.3",
                                "power_threshold_running": p.get("power_threshold_running") or 10.0,
                                "power_threshold_idle": p.get("power_threshold_idle") or 5.0,
                                "debounce_seconds": p.get("debounce_seconds") or 120
                            })
                        if plugs_data:
                            logger.info(f"Loaded {len(plugs_data)} plugs from Supabase REST.")
                            return plugs_data
            except Exception as e:
                logger.debug(f"Could not load plugs from Supabase REST: {e}")

        # 3. Try devices.json fallback
        devices_path = os.path.join(os.path.dirname(__file__), "..", "devices.json")
        if os.path.exists(devices_path):
            try:
                with open(devices_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    plugs_data = []
                    for idx, dev in enumerate(data):
                        dev_id = dev.get("id")
                        local_key = dev.get("key")
                        ip = dev.get("ip") or dev.get("ip_address")
                        if dev_id and local_key and ip:
                            plugs_data.append({
                                "plug_id": str(idx + 1),
                                "machine_id": str(idx + 1),
                                "machine_name": dev.get("name") or f"Washer {idx + 1}",
                                "device_id": dev_id,
                                "local_key": local_key,
                                "ip_address": ip,
                                "protocol_version": "3.3",
                                "power_threshold_running": 10.0,
                                "power_threshold_idle": 5.0,
                                "debounce_seconds": 120
                            })
                    if plugs_data:
                        logger.info(f"Loaded {len(plugs_data)} plugs from devices.json.")
                        return plugs_data
            except Exception as e:
                logger.debug(f"Could not load devices.json: {e}")

        return []

    async def run(self):
        logger.info(f"Starting WashQueue Local Edge Agent for hostel '{self.hostel_id}'...")
        if self.cloud_bridge_url:
            logger.info(f"Target Cloud Bridge: {self.cloud_bridge_url}")
        if self.supabase_url:
            logger.info(f"Target Supabase REST: {self.supabase_url}")

        # If plugs are not loaded, load them locally
        if not self.plugs:
            self.plugs = await self.load_local_plugs()
            for p in self.plugs:
                m_id = p.get("machine_id")
                if m_id and m_id not in self.machine_states:
                    self.machine_states[m_id] = {
                        "machine_id": m_id,
                        "machine_name": p.get("machine_name") or "Machine",
                        "status": "available",
                        "power_w": 0.0,
                        "voltage_v": 230.0,
                        "current_ma": 0.0,
                        "energy_kwh": 0.0,
                        "is_online": True,
                        "recorded_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
                    }

        # Start concurrent polling worker (reads local LAN plugs)
        asyncio.create_task(self.smart_plug_polling_loop())

        # Start 10-second Supabase exchange worker (if Supabase configured)
        if self.supabase_url and self.supabase_key:
            asyncio.create_task(self.supabase_sync_loop())

        # If Cloud Bridge WebSocket is configured, connect and maintain tunnel
        if self.cloud_bridge_url and self.cloud_bridge_url.lower() not in ["none", "off", ""]:
            while self.is_running:
                try:
                    import websockets
                    logger.info(f"Connecting outbound to Cloud Bridge: {self.cloud_url}...")
                    async with websockets.connect(self.cloud_url) as ws:
                        self.ws = ws
                        logger.info("Connected to Cloud Bridge! Ready to receive provisioning & snapshot queries.")
                        
                        # Run listener and heartbeat concurrently
                        listener_task = asyncio.create_task(self.listen_cloud(ws))
                        heartbeat_task = asyncio.create_task(self.heartbeat_loop(ws))
                        
                        done, pending = await asyncio.wait(
                            [listener_task, heartbeat_task],
                            return_when=asyncio.FIRST_COMPLETED
                        )
                        for t in pending:
                            t.cancel()
                except Exception as e:
                    logger.warning(f"WebSocket connection lost or failed: {e}. Retrying in 10 seconds...")
                    self.ws = None
                    await asyncio.sleep(10)
        else:
            logger.info("Running in Serverless mode (no persistent WebSocket). Updates pushed on state change via REST.")
            while self.is_running:
                await asyncio.sleep(3600)

    async def listen_cloud(self, ws):
        async for raw_msg in ws:
            try:
                msg = json.loads(raw_msg)
                mtype = msg.get("type")

                # Cloud pushed updated smart plug configs
                if mtype == "provision_plugs":
                    new_plugs = msg.get("plugs", [])
                    self.plugs = new_plugs
                    logger.info(f"Received provisioning for {len(self.plugs)} plugs from Cloud.")
                    # Initialize default machine states if not set
                    for p in self.plugs:
                        m_id = p.get("machine_id")
                        if m_id and m_id not in self.machine_states:
                            self.machine_states[m_id] = {
                                "machine_id": m_id,
                                "machine_name": p.get("machine_name") or "Machine",
                                "status": "available",
                                "power_w": 0.0,
                                "voltage_v": 230.0,
                                "current_ma": 0.0,
                                "energy_kwh": 0.0,
                                "is_online": True,
                                "recorded_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
                            }

                # Cloud booking interlock: energise on claim (starts the start-grace window), cut on clear
                elif mtype == "relay_command":
                    m_id = str(msg.get("machine_id"))
                    on = bool(msg.get("on"))
                    plug = next((p for p in self.plugs if str(p.get("machine_id")) == m_id), None)
                    if plug:
                        await self.set_plug_relay(plug, on=on)
                    if on and msg.get("resync"):
                        pass  # state sync after (re)connect: keep the relay on, but don't restart the start-grace window
                    elif on:
                        now_utc = datetime.datetime.now(datetime.timezone.utc)
                        self.pending_claims[m_id] = {
                            "grace_until": now_utc + datetime.timedelta(minutes=START_GRACE_MINUTES),
                            "is_active_wash": False
                        }
                    else:
                        self.pending_claims.pop(m_id, None)
                        self.low_power_trackers.pop(m_id, None)

                # Cloud requested on-demand status snapshot (e.g. user login or refresh)
                elif mtype == "request_snapshot":
                    logger.info("On-demand snapshot requested by Cloud. Replying with current state...")
                    snapshot = list(self.machine_states.values())
                    await ws.send(json.dumps({
                        "type": "snapshot_response",
                        "hostel_id": self.hostel_id,
                        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                        "machines": snapshot
                    }))

            except Exception as e:
                logger.error(f"Error handling cloud message: {e}")

    async def heartbeat_loop(self, ws):
        while True:
            try:
                await asyncio.sleep(30)
                if ws and not ws.closed:
                    await ws.send(json.dumps({"type": "heartbeat", "time": datetime.datetime.now(datetime.timezone.utc).isoformat()}))
            except Exception:
                break

    async def smart_plug_polling_loop(self):
        """High-frequency local LAN polling and state inference algorithm."""
        while self.is_running:
            try:
                if self.plugs:
                    for plug in self.plugs:
                        await self.poll_single_plug(plug)
                await self.expire_unstarted_claims()
            except Exception as e:
                logger.error(f"Error in local polling tick: {e}")
            await asyncio.sleep(POLL_INTERVAL_SECONDS)

    async def expire_unstarted_claims(self):
        """Cuts power and tells the cloud to cancel bookings whose machine never drew power in the grace window.
        Only bridge-driven claims are handled here; Supabase-driven claims expire in supabase_sync_loop."""
        if not self.ws or self.supabase_url:
            return
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        for m_id, claim in list(self.pending_claims.items()):
            if claim.get("is_active_wash") or now_utc < claim["grace_until"]:
                continue
            plug = next((p for p in self.plugs if str(p.get("machine_id")) == m_id), None)
            if plug:
                await self.set_plug_relay(plug, on=False)
            self.pending_claims.pop(m_id, None)
            logger.warning(f"Start grace window expired for machine {m_id} with no power draw. Cancelling booking.")
            await self.ws.send(json.dumps({"type": "grace_expired", "hostel_id": self.hostel_id, "machine_id": m_id}))

    async def poll_single_plug(self, plug: Dict[str, Any]):
        m_id = plug.get("machine_id")
        if not m_id:
            return

        m_name = plug.get("machine_name") or "Machine"
        running_thresh = float(plug.get("power_threshold_running", 10.0))
        idle_thresh = float(plug.get("power_threshold_idle", 5.0))
        debounce_sec = int(plug.get("debounce_seconds", 120))

        # Query local plug hardware (tinytuya local TCP 6668)
        reading = await self.fetch_plug_hardware_reading(plug)
        now = datetime.datetime.now(datetime.timezone.utc)
        power = reading.get("power_w", 0.0)

        prev_state = self.machine_states.get(m_id, {}).get("status", "available")
        new_status = prev_state

        # ====================================================
        # WASHING MACHINE STATE DETECTION ALGORITHM (EDGE SIDE)
        # ====================================================
        # 1. Power Spike Detected -> Machine is Washing / In-Use
        if power >= running_thresh:
            self.low_power_trackers.pop(m_id, None)
            if m_id in self.pending_claims:
                self.pending_claims[m_id]["is_active_wash"] = True
            if prev_state in ["available", "idle_full"]:
                new_status = "in_use"
                logger.info(f"⚡ Power spike ({power}W >= {running_thresh}W) on {m_name}. Transition: {prev_state} -> in_use")
                await self.notify_cloud_state_change(m_id, m_name, "in_use", power)

        # 2. Power dropped below idle threshold -> Checking soak debounce window
        elif power < idle_thresh:
            # If still within the 15-minute start grace window and haven't started wash yet, do not trigger debounce
            if m_id in self.pending_claims and not self.pending_claims[m_id].get("is_active_wash", False):
                pass
            elif prev_state == "in_use":
                if m_id not in self.low_power_trackers:
                    self.low_power_trackers[m_id] = now
                    logger.info(f"⏳ Low power ({power}W < {idle_thresh}W) on {m_name}. Soak debounce started ({debounce_sec}s).")
                else:
                    elapsed = (now - self.low_power_trackers[m_id]).total_seconds()
                    if elapsed >= debounce_sec:
                        new_status = "idle_full"
                        self.low_power_trackers.pop(m_id, None)
                        logger.info(f"✅ Debounce complete ({elapsed:.1f}s >= {debounce_sec}s) on {m_name}. Transition: in_use -> idle_full")
                        await self.notify_cloud_state_change(m_id, m_name, "idle_full", power)
            else:
                self.low_power_trackers.pop(m_id, None)
        else:
            self.low_power_trackers.pop(m_id, None)

        # Throttled live telemetry sync (every 30s when actively washing)
        if new_status == "in_use" and self.supabase_url and self.supabase_key and httpx:
            last_sync = self.last_telemetry_sync.get(m_id)
            if not last_sync or (now - last_sync).total_seconds() >= 30:
                self.last_telemetry_sync[m_id] = now
                asyncio.create_task(self.push_telemetry_reading(plug, reading, now))

        # Cache state locally
        self.machine_states[m_id] = {
            "machine_id": m_id,
            "machine_name": m_name,
            "status": new_status,
            "power_w": power,
            "voltage_v": reading.get("voltage_v", 230.0),
            "current_ma": reading.get("current_ma", 0.0),
            "energy_kwh": reading.get("energy_kwh", 0.0),
            "is_online": reading.get("is_online", True),
            "switch_on": reading.get("switch_on", True),
            "recorded_at": now.isoformat()
        }

    async def notify_cloud_state_change(self, machine_id: str, machine_name: str, status: str, power_w: float):
        """Proactively push state change to Cloud Bridge (WebSocket) or Supabase (REST)."""
        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

        # 1. Push via WebSocket Bridge (if connected)
        if self.ws and not self.ws.closed:
            try:
                payload = {
                    "type": "machine_status_change",
                    "hostel_id": self.hostel_id,
                    "machine_id": machine_id,
                    "machine_name": machine_name,
                    "status": status,
                    "power_w": power_w,
                    "timestamp": now_iso
                }
                await self.ws.send(json.dumps(payload))
                logger.info(f"⚡ Pushed state change via WebSocket: {machine_name} -> {status}")
            except Exception as e:
                logger.warning(f"Failed to push state change to WebSocket: {e}")

        # 2. Push via Supabase REST (Serverless $0 mode)
        if self.supabase_url and self.supabase_key and httpx:
            try:
                headers = {
                    "apikey": self.supabase_key,
                    "Authorization": f"Bearer {self.supabase_key}",
                    "Content-Type": "application/json",
                    "Prefer": "return=minimal"
                }
                url = f"{self.supabase_url.rstrip('/')}/rest/v1/machines?id=eq.{machine_id}"
                async with httpx.AsyncClient(timeout=5.0) as client:
                    resp = await client.patch(url, headers=headers, json={"status": status})
                    if resp.is_success:
                        logger.info(f"⚡ Synced state change to Supabase: {machine_name} -> {status}")
                    else:
                        url_name = f"{self.supabase_url.rstrip('/')}/rest/v1/machines?name=eq.{machine_name}"
                        resp2 = await client.patch(url_name, headers=headers, json={"status": status})
                        if resp2.is_success:
                            logger.info(f"⚡ Synced state change to Supabase (by name): {machine_name} -> {status}")
                        else:
                            logger.warning(f"Supabase update failed for {machine_name}: HTTP {resp.status_code}")
            except Exception as e:
                logger.warning(f"Failed to push state change to Supabase REST: {e}")

        # 3. Update local SQLite database if running locally
        try:
            from app.database import async_session
            from app.models import Machine
            from sqlalchemy import update
            import uuid

            async with async_session() as db:
                try:
                    m_uuid = uuid.UUID(machine_id)
                    await db.execute(update(Machine).where(Machine.id == m_uuid).values(status=status))
                except (ValueError, TypeError):
                    await db.execute(update(Machine).where(Machine.name == machine_name).values(status=status))
                await db.commit()
        except Exception:
            pass

    async def set_plug_relay(self, plug: Dict[str, Any], on: bool) -> bool:
        """Toggles smart plug relay ON or OFF via local LAN socket."""
        dev_id = plug.get("device_id")
        ip = plug.get("ip_address")
        local_key = plug.get("local_key")
        version = float(plug.get("protocol_version", 3.3))
        m_name = plug.get("machine_name") or "Machine"

        if tinytuya and ip and local_key and dev_id:
            try:
                loop = asyncio.get_event_loop()
                def _set():
                    d = tinytuya.OutletDevice(dev_id, ip, local_key)
                    d.set_version(version)
                    d.set_socketPersistent(False)
                    return d.set_status(on, 1)
                res = await asyncio.wait_for(loop.run_in_executor(None, _set), timeout=2.5)
                logger.info(f"🔌 Relay for {m_name} set to {'ON' if on else 'OFF'}: {res}")
                return True
            except Exception as e:
                logger.warning(f"Could not toggle relay for {m_name}: {e}")
                return False
        return False

    async def push_telemetry_reading(self, plug: Dict[str, Any], reading: Dict[str, Any], timestamp: datetime.datetime):
        """Emits throttled electrical metrics to Supabase telemetry_readings."""
        if not (self.supabase_url and self.supabase_key and httpx):
            return
        plug_id = plug.get("plug_id")
        if not plug_id:
            return
        try:
            import uuid
            plug_uuid = str(uuid.UUID(str(plug_id)))
        except Exception:
            return

        try:
            headers = {
                "apikey": self.supabase_key,
                "Authorization": f"Bearer {self.supabase_key}",
                "Content-Type": "application/json",
                "Prefer": "return=minimal"
            }
            body = {
                "plug_id": plug_uuid,
                "voltage_v": reading.get("voltage_v", 230.0),
                "current_ma": reading.get("current_ma", 0.0),
                "power_w": reading.get("power_w", 0.0),
                "energy_kwh": reading.get("energy_kwh", 0.0),
                "switch_on": reading.get("switch_on", True),
                "recorded_at": timestamp.isoformat()
            }
            async with httpx.AsyncClient(timeout=4.0) as client:
                await client.post(f"{self.supabase_url.rstrip('/')}/rest/v1/telemetry_readings", headers=headers, json=body)
        except Exception:
            pass

    async def supabase_sync_loop(self):
        """
        10-Second Exchange Loop with Supabase (Outbound Only):
        1. Queries active bookings (cleared_at IS NULL).
        2. Detects newly claimed machines -> energizes relay ON (LAN socket) & starts 15m grace window.
        3. Detects cleared bookings in Supabase -> de-energizes relay OFF.
        4. Detects expired 15m grace window with 0W -> auto-cancels booking in Supabase & de-energizes relay OFF.
        """
        logger.info("Starting 10-second Supabase exchange worker (Outbound REST)...")
        headers = {
            "apikey": self.supabase_key,
            "Authorization": f"Bearer {self.supabase_key}",
            "Content-Type": "application/json"
        }
        while self.is_running:
            try:
                if httpx and self.supabase_url and self.supabase_key:
                    async with httpx.AsyncClient(timeout=8.0) as client:
                        # 1. Fetch active bookings from Supabase
                        url = f"{self.supabase_url.rstrip('/')}/rest/v1/bookings?cleared_at=is.null&select=id,machine_id,user_id,started_at,estimated_end_at"
                        resp = await client.get(url, headers=headers)
                        if resp.is_success:
                            active_bookings = resp.json()
                            active_machine_ids = set()

                            now_utc = datetime.datetime.now(datetime.timezone.utc)

                            for b in active_bookings:
                                raw_mid = b.get("machine_id")
                                if not raw_mid:
                                    continue
                                m_id = str(raw_mid)
                                active_machine_ids.add(m_id)

                                # Parse started_at
                                raw_start = b.get("started_at")
                                try:
                                    start_dt = datetime.datetime.fromisoformat(raw_start.replace("Z", "+00:00"))
                                except Exception:
                                    start_dt = now_utc

                                # Check if this is a newly detected claim
                                if m_id not in self.pending_claims:
                                    grace_until = start_dt + datetime.timedelta(minutes=15)
                                    self.pending_claims[m_id] = {
                                        "booking_id": b.get("id"),
                                        "user_id": b.get("user_id"),
                                        "started_at": start_dt,
                                        "grace_until": grace_until,
                                        "is_active_wash": False
                                    }
                                    logger.info(f"🔔 Remote booking detected for machine {m_id}. Turning relay ON (15m grace active).")
                                    # Energize smart plug relay ON
                                    plug = next((p for p in self.plugs if str(p.get("machine_id")) == m_id), None)
                                    if plug:
                                        await self.set_plug_relay(plug, on=True)
                                    if m_id in self.machine_states:
                                        self.machine_states[m_id]["status"] = "in_use"

                            # Check for bookings cleared in Supabase
                            for m_id in list(self.pending_claims.keys()):
                                if m_id not in active_machine_ids:
                                    logger.info(f"Booking cleared in cloud for machine {m_id}. Turning relay OFF.")
                                    plug = next((p for p in self.plugs if str(p.get("machine_id")) == m_id), None)
                                    if plug:
                                        await self.set_plug_relay(plug, on=False)
                                    self.pending_claims.pop(m_id, None)
                                    if m_id in self.machine_states:
                                        self.machine_states[m_id]["status"] = "available"

                            # Check for 15-minute grace expiry on unstarted washers
                            for m_id, claim in list(self.pending_claims.items()):
                                if not claim.get("is_active_wash", False):
                                    if now_utc >= claim.get("grace_until", now_utc):
                                        logger.warning(f"⏳ 15-minute start grace window expired for machine {m_id} (0W power). Auto-cancelling booking.")
                                        b_id = claim.get("booking_id")
                                        # Auto-cancel booking in Supabase
                                        if b_id:
                                            await client.patch(
                                                f"{self.supabase_url.rstrip('/')}/rest/v1/bookings?id=eq.{b_id}",
                                                headers=headers,
                                                json={"cleared_at": now_utc.isoformat()}
                                            )
                                        # Reset machine status to available
                                        await client.patch(
                                            f"{self.supabase_url.rstrip('/')}/rest/v1/machines?id=eq.{m_id}",
                                            headers=headers,
                                            json={"status": "available"}
                                        )
                                        # De-energize smart plug relay OFF
                                        plug = next((p for p in self.plugs if str(p.get("machine_id")) == m_id), None)
                                        if plug:
                                            await self.set_plug_relay(plug, on=False)
                                        self.pending_claims.pop(m_id, None)
                                        if m_id in self.machine_states:
                                            self.machine_states[m_id]["status"] = "available"
            except Exception as ex:
                logger.warning(f"Error in Supabase 10-second sync loop: {ex}")

            await asyncio.sleep(10.0)

    async def fetch_plug_hardware_reading(self, plug: Dict[str, Any]) -> Dict[str, Any]:
        """Reads local plug over TCP 6668 or returns fallback telemetry."""
        dev_id = plug.get("device_id")
        ip = plug.get("ip_address")
        local_key = plug.get("local_key")
        version = float(plug.get("protocol_version", 3.3))

        if tinytuya and ip and local_key and dev_id:
            try:
                loop = asyncio.get_event_loop()
                def _read():
                    d = tinytuya.OutletDevice(dev_id, ip, local_key)
                    d.set_version(version)
                    d.set_socketPersistent(False)
                    return d.status()

                raw = await asyncio.wait_for(loop.run_in_executor(None, _read), timeout=1.5)
                if isinstance(raw, dict) and "dps" in raw:
                    dps = raw["dps"]
                    return {
                        "power_w": float(dps.get("19", 0)) / 10.0,
                        "voltage_v": float(dps.get("20", 2300)) / 10.0,
                        "current_ma": float(dps.get("18", 0)),
                        "switch_on": bool(dps.get("1", True)),
                        "is_online": True
                    }
            except Exception:
                pass

        # Fallback reading
        prev = self.machine_states.get(plug.get("machine_id", ""), {})
        return {
            "power_w": prev.get("power_w", 0.0),
            "voltage_v": 230.0,
            "current_ma": 0.0,
            "switch_on": True,
            "is_online": True
        }

if __name__ == "__main__":
    agent = LocalEdgeAgent()
    try:
        asyncio.run(agent.run())
    except KeyboardInterrupt:
        logger.info("Local Edge Agent stopped by user.")
