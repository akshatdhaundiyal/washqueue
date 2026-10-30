import asyncio
import datetime
import logging
from typing import Dict, Optional
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

try:
    from app.database import async_session
    from app.models import SmartPlug, Machine, TelemetryReading, Booking, HourlyTelemetryAggregate
    from app.smart_plug_providers.registry import get_provider
    from app.websocket_manager import ws_manager
    from app.cloud_sync_service import CloudSyncService
except ImportError:
    from .database import async_session
    from .models import SmartPlug, Machine, TelemetryReading, Booking, HourlyTelemetryAggregate
    from .smart_plug_providers.registry import get_provider
    from .websocket_manager import ws_manager
    from .cloud_sync_service import CloudSyncService

logger = logging.getLogger("washqueue-telemetry-service")
logger.setLevel(logging.INFO)

# In-memory tracking for soak cycle debounce: plug_id -> datetime when power dropped below threshold
_low_power_trackers: Dict[str, datetime.datetime] = {}
# In-memory tracking for adaptive polling cadence: plug_id -> datetime of last poll attempt
_last_poll_timestamps: Dict[str, datetime.datetime] = {}

async def poll_all_smart_plugs():
    """
    Main loop iteration: polls registered smart plugs using adaptive cadence
    (10s for active in-use machines, 30s for idle / available plugs).
    """
    async with async_session() as db:
        try:
            now_utc = datetime.datetime.now(datetime.timezone.utc)
            # Fetch all smart plugs
            result = await db.execute(select(SmartPlug))
            plugs = list(result.scalars().all())
            
            for plug in plugs:
                plug_id_str = str(plug.id)
                
                # Determine adaptive polling interval: 10s if active machine, 30s if idle/standby
                interval_sec = 30.0
                if plug.machine_id:
                    m_res = await db.execute(select(Machine.status).where(Machine.id == plug.machine_id))
                    m_status = m_res.scalar_one_or_none()
                    if m_status == "in_use":
                        interval_sec = 10.0

                last_poll = _last_poll_timestamps.get(plug_id_str)
                if last_poll is not None:
                    elapsed = (now_utc - last_poll).total_seconds()
                    if elapsed < interval_sec:
                        continue  # Skip this tick to protect device microcontroller from over-polling

                _last_poll_timestamps[plug_id_str] = now_utc
                await process_plug_telemetry(db, plug)
                
            await db.commit()
        except Exception as e:
            logger.error(f"Error during telemetry polling tick: {e}")
            await db.rollback()

async def process_plug_telemetry(db: AsyncSession, plug: SmartPlug):
    plug_id_str = str(plug.id)
    try:
        provider = get_provider(plug.provider)
        reading = await provider.get_telemetry(
            device_id=plug.device_id,
            local_key=plug.local_key,
            ip_address=plug.ip_address,
            protocol_version=plug.protocol_version
        )
        
        now = getattr(reading, "timestamp", None) or datetime.datetime.now(datetime.timezone.utc)
        reading_ok = reading.raw_dps is not None and "error" not in reading.raw_dps
        
        # 1. Update plug online & health state with 3-miss grace buffer
        if reading_ok:
            plug.is_online = True
            plug.last_seen_at = now
            plug.consecutive_failures = 0
            plug.last_error = None
        else:
            plug.consecutive_failures = (plug.consecutive_failures or 0) + 1
            # Only transition is_online to False once consecutive failures reach threshold (3)
            if plug.consecutive_failures >= 3:
                plug.is_online = False

            if isinstance(reading.raw_dps, dict) and "error" in reading.raw_dps:
                plug.last_error = str(reading.raw_dps["error"])
            else:
                plug.last_error = "Device unreachable"

        is_online = plug.is_online

        # 2. Record telemetry reading if reading is valid
        source_tag = getattr(reading, "source", "local") or "local"
        if reading_ok and reading.power_w is not None:
            telemetry_entry = TelemetryReading(
                plug_id=plug.id,
                voltage_v=reading.voltage_v,
                current_ma=reading.current_ma,
                power_w=reading.power_w,
                energy_kwh=reading.energy_kwh,
                switch_on=reading.switch_on,
                source=source_tag,
                recorded_at=now
            )
            db.add(telemetry_entry)

        # Broadcast real-time telemetry update over WebSocket to connected Admin dashboards (< 10ms)
        asyncio.create_task(ws_manager.broadcast({
            "type": "telemetry_update",
            "plug_id": str(plug.id),
            "is_online": is_online,
            "telemetry": {
                "voltage_v": reading.voltage_v if is_online else None,
                "current_ma": reading.current_ma if is_online else None,
                "power_w": reading.power_w if is_online else None,
                "energy_kwh": reading.energy_kwh if is_online else None,
                "switch_on": reading.switch_on if is_online else False,
                "source": source_tag,
                "recorded_at": now.isoformat()
            }
        }))

        # 3. State Inference Logic (if plug is mapped to a machine)
        if plug.machine_id:
            machine_result = await db.execute(select(Machine).where(Machine.id == plug.machine_id))
            machine = machine_result.scalar_one_or_none()
            
            if machine:
                if not is_online:
                    _low_power_trackers.pop(plug_id_str, None)
                    if machine.status != "offline":
                        logger.info(f"🔌 Smart plug for {machine.name} is offline. Updating status to 'offline'.")
                        machine.status = "offline"
                        asyncio.create_task(ws_manager.broadcast({
                            "type": "machine_status_change",
                            "machine_id": str(machine.id),
                            "machine_name": machine.name,
                            "status": "offline",
                            "power_w": 0.0
                        }))
                        asyncio.create_task(CloudSyncService.queue_event("machine_status_change", {
                            "machine_id": str(machine.id),
                            "machine_name": machine.name,
                            "status": "offline",
                            "power_w": 0.0
                        }))
                elif reading.power_w is not None:
                    power = reading.power_w
                    running_threshold = plug.power_threshold_running or 10.0
                    idle_threshold = plug.power_threshold_idle or 5.0
                    debounce_sec = plug.debounce_seconds or 120

                    # Machine recovered from offline state
                    if machine.status == "offline":
                        machine.status = "available"
                        asyncio.create_task(ws_manager.broadcast({
                            "type": "machine_status_change",
                            "machine_id": str(machine.id),
                            "machine_name": machine.name,
                            "status": "available",
                            "power_w": power
                        }))
                        asyncio.create_task(CloudSyncService.queue_event("machine_status_change", {
                            "machine_id": str(machine.id),
                            "machine_name": machine.name,
                            "status": "available",
                            "power_w": power
                        }))

                    # High power draw detected: Machine is actively running
                    if power >= running_threshold:
                        _low_power_trackers.pop(plug_id_str, None)
                        if machine.status in ["available", "idle_full"]:
                            logger.info(f"⚡ Power spike ({power}W >= {running_threshold}W) on {machine.name}. Setting status to 'in_use'.")
                            machine.status = "in_use"
                            
                            # Trigger local WebSocket broadcast & Cloud Sync
                            asyncio.create_task(ws_manager.broadcast({
                                "type": "machine_status_change",
                                "machine_id": str(machine.id),
                                "machine_name": machine.name,
                                "status": "in_use",
                                "power_w": power
                            }))
                            asyncio.create_task(CloudSyncService.queue_event("machine_status_change", {
                                "machine_id": str(machine.id),
                                "machine_name": machine.name,
                                "status": "in_use",
                                "power_w": power
                            }))

                    # Low power draw: Machine might have finished, or is soaking
                    elif power < idle_threshold:
                        if machine.status == "in_use":
                            if plug_id_str not in _low_power_trackers:
                                _low_power_trackers[plug_id_str] = now
                                logger.info(f"⏳ Low power ({power}W < {idle_threshold}W) on {machine.name}. Starting {debounce_sec}s soak debounce window.")
                            else:
                                elapsed = (now - _low_power_trackers[plug_id_str]).total_seconds()
                                if elapsed >= debounce_sec:
                                    logger.info(f"✅ Debounce complete ({elapsed:.1f}s >= {debounce_sec}s) for {machine.name}. Setting status to 'idle_full'.")
                                    machine.status = "idle_full"
                                    _low_power_trackers.pop(plug_id_str, None)

                                    asyncio.create_task(ws_manager.broadcast({
                                        "type": "machine_status_change",
                                        "machine_id": str(machine.id),
                                        "machine_name": machine.name,
                                        "status": "idle_full",
                                        "power_w": power
                                    }))
                                    asyncio.create_task(CloudSyncService.queue_event("machine_status_change", {
                                        "machine_id": str(machine.id),
                                        "machine_name": machine.name,
                                        "status": "idle_full",
                                        "power_w": power
                                    }))
                        else:
                            _low_power_trackers.pop(plug_id_str, None)
                    else:
                        _low_power_trackers.pop(plug_id_str, None)

    except Exception as e:
        logger.error(f"Failed to process smart plug {plug.device_id} ({plug.ip_address}): {e}")

async def start_telemetry_polling_loop(interval_seconds: int = 5):
    """
    Background worker loop for polling smart plugs.
    Ticks every interval_seconds (default 5s) with adaptive per-plug cadence (10s active / 30s idle).
    """
    logger.info(f"Starting WashQueue adaptive smart plug telemetry service (tick: {interval_seconds}s, cadence: 10s active / 30s idle)...")
    while True:
        try:
            await poll_all_smart_plugs()
        except Exception as e:
            logger.error(f"Unhandled exception in telemetry loop: {e}")
        await asyncio.sleep(interval_seconds)

async def aggregate_and_prune_old_telemetry(retention_hours: int = 48):
    """
    Dual-tier retention policy:
    1. Aggregates telemetry older than retention_hours into hourly buckets.
    2. Deletes raw high-frequency telemetry samples older than retention_hours.
    """
    now = datetime.datetime.now(datetime.timezone.utc)
    cutoff = now - datetime.timedelta(hours=retention_hours)

    async with async_session() as db:
        try:
            from sqlalchemy import delete, func

            # 1. Query readings older than cutoff that have power values
            res = await db.execute(
                select(TelemetryReading)
                .where(TelemetryReading.recorded_at < cutoff)
                .order_by(TelemetryReading.recorded_at.asc())
            )
            old_readings = list(res.scalars().all())
            if not old_readings:
                return

            logger.info(f"Aggregating {len(old_readings)} telemetry readings older than {retention_hours}h...")

            # Group by (plug_id, hour_start)
            buckets = {}
            for r in old_readings:
                # Truncate timestamp to top of hour
                r_time = r.recorded_at if r.recorded_at.tzinfo else r.recorded_at.replace(tzinfo=datetime.timezone.utc)
                hour_key = (r.plug_id, r_time.replace(minute=0, second=0, microsecond=0))
                if hour_key not in buckets:
                    buckets[hour_key] = []
                buckets[hour_key].append(r)

            for (plug_id, hour_start), samples in buckets.items():
                powers = [s.power_w for s in samples if s.power_w is not None]
                if not powers:
                    continue
                peak_w = max(powers)
                avg_w = sum(powers) / len(powers)
                energies = [s.energy_kwh for s in samples if s.energy_kwh is not None]
                total_energy = max(energies) - min(energies) if len(energies) > 1 else (energies[0] if energies else 0.0)

                aggr = HourlyTelemetryAggregate(
                    plug_id=plug_id,
                    hour_start=hour_start,
                    peak_power_w=round(peak_w, 2),
                    avg_power_w=round(avg_w, 2),
                    total_energy_kwh=round(max(0.0, total_energy), 4),
                    samples_count=len(samples)
                )
                db.add(aggr)

            # 2. Prune raw readings older than cutoff
            await db.execute(
                delete(TelemetryReading).where(TelemetryReading.recorded_at < cutoff)
            )
            await db.commit()
            logger.info(f"Successfully pruned raw telemetry readings older than {retention_hours}h.")
        except Exception as e:
            logger.error(f"Error in telemetry aggregation and pruning: {e}")
            await db.rollback()

async def start_telemetry_pruning_worker(retention_hours: int = 48, interval_seconds: int = 3600):
    """Hourly background worker for dual-tier telemetry retention and pruning."""
    logger.info(f"Starting Telemetry Dual-Tier Pruning Worker (retention: {retention_hours}h)...")
    # Initial delay before first run
    await asyncio.sleep(30)
    while True:
        try:
            await aggregate_and_prune_old_telemetry(retention_hours=retention_hours)
        except Exception as e:
            logger.error(f"Unhandled error in pruning worker: {e}")
        await asyncio.sleep(interval_seconds)

