import asyncio
import hmac
import uuid
import datetime
import logging
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import async_session
from app.models import Machine, SmartPlug, Hostel, TelemetryReading, SystemSetting, Booking
from app.websocket_manager import ws_manager
from app.repositories import BookingRepository, QueueRepository

logger = logging.getLogger("washqueue-bridge")
logger.setLevel(logging.INFO)

router = APIRouter(prefix="/api/bridge", tags=["bridge"])

# Active Edge connections: hostel_id -> WebSocket
active_edges: Dict[str, WebSocket] = {}

# Edge connection metadata: hostel_id -> dict
edge_meta: Dict[str, Dict[str, Any]] = {}

# Cached snapshots: hostel_id -> {"machines": [...], "updated_at": datetime}
edge_snapshots: Dict[str, Dict[str, Any]] = {}

# Pending snapshot request futures: hostel_id -> asyncio.Future
_pending_snapshot_requests: Dict[str, asyncio.Future] = {}

CACHE_TTL_SECONDS = 10

class EdgeBridgeManager:
    @staticmethod
    def is_connected(hostel_id: str) -> bool:
        return hostel_id in active_edges

    @staticmethod
    def get_connected_edges_summary() -> List[Dict[str, Any]]:
        result = []
        now = datetime.datetime.now(datetime.timezone.utc)
        for hid, meta in edge_meta.items():
            last_seen = meta.get("last_seen", now)
            age_sec = (now - last_seen).total_seconds() if isinstance(last_seen, datetime.datetime) else 0
            result.append({
                "hostel_id": hid,
                "connected": hid in active_edges,
                "connected_at": meta.get("connected_at"),
                "last_seen": last_seen,
                "age_seconds": round(age_sec, 1),
                "client_ip": meta.get("client_ip")
            })
        return result

    @staticmethod
    def get_cached_snapshot(hostel_id: str) -> Optional[Dict[str, Any]]:
        return edge_snapshots.get(hostel_id)

    @classmethod
    async def request_fresh_snapshot(cls, hostel_id: str, timeout: float = 2.0) -> Optional[List[Dict[str, Any]]]:
        """
        On-Demand Pull:
        1. If cached snapshot is younger than CACHE_TTL_SECONDS (10s), return it immediately.
        2. If older and Edge is connected, send 'request_snapshot' down to Edge and await response.
        3. Fallback to cached or None if Edge offline / timed out.
        """
        cached = edge_snapshots.get(hostel_id)
        now = datetime.datetime.now(datetime.timezone.utc)
        if cached:
            updated_at = cached.get("updated_at")
            if updated_at and (now - updated_at).total_seconds() < CACHE_TTL_SECONDS:
                return cached.get("machines")

        ws = active_edges.get(hostel_id)
        if not ws:
            return cached.get("machines") if cached else None

        # Create or reuse a future for this hostel
        fut = asyncio.get_event_loop().create_future()
        _pending_snapshot_requests[hostel_id] = fut

        try:
            await ws.send_json({"type": "request_snapshot", "timestamp": now.isoformat()})
            res = await asyncio.wait_for(fut, timeout=timeout)
            return res
        except (asyncio.TimeoutError, Exception) as e:
            logger.warning(f"On-demand snapshot request to edge '{hostel_id}' timed out / failed: {e}")
            return cached.get("machines") if cached else None
        finally:
            _pending_snapshot_requests.pop(hostel_id, None)

    @staticmethod
    async def send_relay(hostel_id: str, machine_id, on: bool) -> bool:
        """Tells the hostel's edge agent to switch the machine's plug relay. False if no edge is connected."""
        ws = active_edges.get(hostel_id)
        if not ws:
            return False
        try:
            await ws.send_json({"type": "relay_command", "machine_id": str(machine_id), "on": on})
            return True
        except Exception as e:
            logger.warning(f"Failed to send relay command to edge '{hostel_id}': {e}")
            return False

    @classmethod
    async def provision_edge_plugs(cls, hostel_id: str, ws: WebSocket):
        """Pushes smart plug configs and machine assignments down to the local edge."""
        async with async_session() as db:
            result = await db.execute(
                select(SmartPlug, Machine)
                .join(Machine, SmartPlug.machine_id == Machine.id, isouter=True)
                .where((Machine.hostel_id == hostel_id) | (SmartPlug.machine_id.is_(None)))
            )
            rows = result.all()
            plugs_data = []
            for plug, machine in rows:
                plugs_data.append({
                    "plug_id": str(plug.id),
                    "machine_id": str(machine.id) if machine else None,
                    "machine_name": machine.name if machine else None,
                    "device_id": plug.device_id,
                    "local_key": plug.local_key,
                    "ip_address": plug.ip_address,
                    "protocol_version": plug.protocol_version or "3.3",
                    "power_threshold_running": plug.power_threshold_running or 10.0,
                    "power_threshold_idle": plug.power_threshold_idle or 5.0,
                    "debounce_seconds": plug.debounce_seconds or 120
                })

            await ws.send_json({
                "type": "provision_plugs",
                "hostel_id": hostel_id,
                "plugs": plugs_data
            })
            logger.info(f"Provisioned {len(plugs_data)} smart plugs to edge '{hostel_id}'.")

            # Resync relays so a clear/claim that happened while the edge was offline is not lost
            if settings.relay_interlock:
                machine_ids = [m.id for _, m in rows if m]
                booked = set()
                if machine_ids:
                    booked = set((await db.execute(
                        select(Booking.machine_id).where(Booking.machine_id.in_(machine_ids), Booking.cleared_at.is_(None))
                    )).scalars().all())
                for mid in machine_ids:
                    await ws.send_json({"type": "relay_command", "machine_id": str(mid), "on": mid in booked, "resync": True})

    @classmethod
    async def broadcast_plug_provisioning(cls, hostel_id: Optional[str] = None):
        """Broadcasts updated smart plug configurations to connected edge bridge(s)."""
        if hostel_id:
            ws = active_edges.get(hostel_id)
            if ws:
                try:
                    await cls.provision_edge_plugs(hostel_id, ws)
                except Exception as e:
                    logger.warning(f"Failed to reprovision plugs to edge '{hostel_id}': {e}")
        else:
            for hid, ws in list(active_edges.items()):
                try:
                    await cls.provision_edge_plugs(hid, ws)
                except Exception as e:
                    logger.warning(f"Failed to reprovision plugs to edge '{hid}': {e}")


@router.websocket("/edge")
async def edge_websocket_endpoint(
    websocket: WebSocket,
    hostel_id: str = Query(..., description="Hostel identifier"),
    token: str = Query(..., description="Shared bridge secret token")
):
    # 1. Authenticate Edge Token against DB or environment
    expected_token = None
    async with async_session() as db:
        token_setting = (await db.execute(select(SystemSetting).where(SystemSetting.key == "edge_bridge_token"))).scalar_one_or_none()
        if token_setting and token_setting.value:
            expected_token = token_setting.value

    if not expected_token:
        expected_token = settings.edge_bridge_token

    if not expected_token or not hmac.compare_digest(token.encode(), expected_token.encode()):
        logger.warning(f"Rejected Edge WebSocket connection for '{hostel_id}': Invalid or unconfigured token.")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()
    now = datetime.datetime.now(datetime.timezone.utc)
    client_ip = websocket.client.host if websocket.client else "unknown"

    active_edges[hostel_id] = websocket
    edge_meta[hostel_id] = {
        "connected_at": now,
        "last_seen": now,
        "client_ip": client_ip
    }
    logger.info(f"🔌 Edge connected for hostel '{hostel_id}' from {client_ip}.")

    try:
        # 2. Provision Plugs Config down to Edge
        await EdgeBridgeManager.provision_edge_plugs(hostel_id, websocket)

        # 3. Message Loop
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")
            edge_meta[hostel_id]["last_seen"] = datetime.datetime.now(datetime.timezone.utc)

            # Handle Heartbeat
            if msg_type == "heartbeat":
                await websocket.send_json({"type": "heartbeat_ack", "time": datetime.datetime.now(datetime.timezone.utc).isoformat()})

            # Handle On-Demand Snapshot Response from Edge
            elif msg_type == "snapshot_response":
                machines_list = data.get("machines", [])
                now_utc = datetime.datetime.now(datetime.timezone.utc)
                edge_snapshots[hostel_id] = {
                    "machines": machines_list,
                    "updated_at": now_utc
                }

                # Update database machine states
                async with async_session() as db:
                    for m in machines_list:
                        m_id = m.get("machine_id")
                        st = m.get("status")
                        if m_id and st:
                            try:
                                await db.execute(
                                    update(Machine).where(Machine.id == uuid.UUID(m_id)).values(status=st)
                                )
                            except Exception as ex:
                                logger.debug(f"Could not update machine {m_id}: {ex}")
                    await db.commit()

                # Resolve waiting future if an on-demand request is pending
                fut = _pending_snapshot_requests.get(hostel_id)
                if fut and not fut.done():
                    fut.set_result(machines_list)

            # Edge cut power because nobody started the machine within the grace window
            elif msg_type == "grace_expired":
                try:
                    m_uuid = uuid.UUID(str(data.get("machine_id")))
                except ValueError:
                    continue
                async with async_session() as db:
                    machine = (await db.execute(
                        select(Machine).where(Machine.id == m_uuid, Machine.hostel_id == hostel_id)
                    )).scalar_one_or_none()
                    if machine:
                        booking = await BookingRepository.get_active_booking(db, m_uuid)
                        if booking:
                            await BookingRepository.clear_booking(db, booking.id)
                        machine.status = "available"
                        nxt = await QueueRepository.get_next_in_queue(db, m_uuid)
                        if nxt:
                            await QueueRepository.update_queue_status(db, nxt.id, "notified")
                        await db.commit()
                        await ws_manager.broadcast({
                            "type": "machine_status_change",
                            "hostel_id": hostel_id,
                            "machine_id": str(m_uuid),
                            "machine_name": machine.name,
                            "status": "available",
                            "power_w": 0.0
                        })

            # Handle Proactive Status Change Pushed by Edge
            elif msg_type == "machine_status_change":
                m_id = data.get("machine_id")
                m_name = data.get("machine_name")
                st = data.get("status")
                p_w = data.get("power_w")

                logger.info(f"⚡ State change from Edge '{hostel_id}': {m_name} -> {st} ({p_w}W)")
                async with async_session() as db:
                    if m_id and st:
                        try:
                            await db.execute(
                                update(Machine).where(Machine.id == uuid.UUID(m_id)).values(status=st)
                            )
                            await db.commit()
                        except Exception as ex:
                            logger.error(f"Error persisting machine status change: {ex}")

                # Invalidate snapshot cache timestamp so next pull will be fresh
                if hostel_id in edge_snapshots:
                    edge_snapshots[hostel_id]["updated_at"] = datetime.datetime.now(datetime.timezone.utc)

                # Broadcast to connected student browsers viewing this hostel
                await ws_manager.broadcast({
                    "type": "machine_status_change",
                    "hostel_id": hostel_id,
                    "machine_id": m_id,
                    "machine_name": m_name,
                    "status": st,
                    "power_w": p_w
                })

    except WebSocketDisconnect:
        logger.info(f"Edge disconnected for hostel '{hostel_id}'.")
    except Exception as e:
        logger.error(f"Edge WebSocket error for hostel '{hostel_id}': {e}")
    finally:
        # A reconnect may already have replaced this socket; only remove our own registration
        if active_edges.get(hostel_id) is websocket:
            active_edges.pop(hostel_id, None)
            if hostel_id in edge_meta:
                edge_meta[hostel_id]["last_seen"] = datetime.datetime.now(datetime.timezone.utc)
