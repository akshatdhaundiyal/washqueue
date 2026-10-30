import pytest
import pytest_asyncio
import json
import asyncio
from starlette.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.database import init_db_schema, async_session
from app.models import Machine, SmartPlug, SystemSetting, Hostel
from app.routers.bridge import EdgeBridgeManager

@pytest_asyncio.fixture(autouse=True)
async def setup_bridge_test():
    await init_db_schema()
    async with async_session() as db:
        token_setting = (await db.execute(select(SystemSetting).where(SystemSetting.key == "edge_bridge_token"))).scalar_one_or_none()
        if token_setting:
            token_setting.value = "test-edge-token"
        else:
            db.add(SystemSetting(key="edge_bridge_token", value="test-edge-token"))

        h_setting = (await db.execute(select(Hostel).where(Hostel.id == "block-b"))).scalar_one_or_none()
        if not h_setting:
            db.add(Hostel(id="block-b", name="Block B", code="BLOCK-B"))

        await db.commit()
    yield

def test_bridge_websocket_handshake_and_proactive_status():
    client = TestClient(app)

    # 1. Invalid token should be rejected
    with pytest.raises(Exception):
        with client.websocket_connect("/api/bridge/edge?hostel_id=block-b&token=wrong-token") as ws:
            pass

    # 2. Valid token connects and receives provision_plugs
    with client.websocket_connect("/api/bridge/edge?hostel_id=block-b&token=test-edge-token") as ws:
        # First message must be plug provisioning
        init_msg = ws.receive_json()
        assert init_msg["type"] == "provision_plugs"
        assert init_msg["hostel_id"] == "block-b"

        # 3. Edge sends a proactive status change (in_use -> idle_full)
        ws.send_json({
            "type": "machine_status_change",
            "hostel_id": "block-b",
            "machine_id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
            "machine_name": "Test Washer",
            "status": "in_use",
            "power_w": 250.0
        })

        # 4. Heartbeat
        ws.send_json({"type": "heartbeat"})
        hb_ack = ws.receive_json()
        assert hb_ack["type"] == "heartbeat_ack"
