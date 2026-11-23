import time
import uuid
import pytest
import pytest_asyncio
from starlette.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.config import settings
from app.database import init_db_schema, async_session
from app.models import Machine, SmartPlug, SystemSetting, Hostel

EDGE_TOKEN = "relay-test-edge-token"

@pytest_asyncio.fixture
async def relay_machine(monkeypatch):
    await init_db_schema()
    monkeypatch.setattr(settings, "relay_interlock", True)
    monkeypatch.setattr(settings, "edge_bridge_token", EDGE_TOKEN)
    machine_id = uuid.uuid4()
    async with async_session() as db:
        for key, val in (("edge_bridge_token", EDGE_TOKEN),):
            row = (await db.execute(select(SystemSetting).where(SystemSetting.key == key))).scalar_one_or_none()
            if row:
                row.value = val
            else:
                db.add(SystemSetting(key=key, value=val))
        if not (await db.execute(select(Hostel).where(Hostel.id == "block-b"))).scalar_one_or_none():
            db.add(Hostel(id="block-b", name="Block B", code="BLOCK-B"))
        db.add(Machine(id=machine_id, name=f"Relay Washer {machine_id.hex[:6]}", status="available", hostel_id="block-b"))
        await db.flush()
        db.add(SmartPlug(machine_id=machine_id, device_id=f"dev{machine_id.hex[:8]}", local_key="k", ip_address="10.0.0.9", is_online=True))
        await db.commit()
    return str(machine_id)

def test_claim_clear_drive_relay_and_grace_expiry(relay_machine):
    mid = relay_machine
    c = TestClient(app)
    reg = c.post("/api/auth/register", json={
        "name": f"Relay Tester {mid[:6]}", "room_number": "RT1", "password": "relay-pass-1", "hostel_id": "block-b"
    }).json()
    auth = {"Authorization": f"Bearer {reg['token']}"}
    claim = lambda: c.post(f"/api/machines/{mid}/claim", json={"user_id": reg["id"]}, headers=auth)

    # No edge connected: a plugged machine cannot be claimed under the interlock
    assert claim().status_code == 503

    with c.websocket_connect(f"/api/bridge/edge?hostel_id=block-b&token={EDGE_TOKEN}") as ws:
        assert ws.receive_json()["type"] == "provision_plugs"

        assert claim().status_code == 200
        assert ws.receive_json() == {"type": "relay_command", "machine_id": mid, "on": True}

        assert c.post(f"/api/machines/{mid}/clear", headers=auth).status_code == 200
        assert ws.receive_json() == {"type": "relay_command", "machine_id": mid, "on": False}

        # Claim again, then the edge reports nobody started the machine within the grace window
        assert claim().status_code == 200
        assert ws.receive_json()["on"] is True
        ws.send_json({"type": "grace_expired", "hostel_id": "block-b", "machine_id": mid})
        for _ in range(50):
            m = next(x for x in c.get("/api/machines?hostel_id=block-b").json() if x["id"] == mid)
            if m["active_booking"] is None and m["status"] == "available":
                break
            time.sleep(0.1)
        assert m["active_booking"] is None and m["status"] == "available"

@pytest.mark.asyncio
async def test_edge_agent_handles_relay_command_and_expires_grace(monkeypatch):
    import datetime, json
    from app.edge_daemon import LocalEdgeAgent

    agent = LocalEdgeAgent(hostel_id="block-b", token="t")
    agent.plugs = [{"machine_id": "m1", "device_id": "d", "ip_address": "1.2.3.4", "local_key": "k"}]
    relay_calls, sent = [], []
    async def fake_relay(plug, on):
        relay_calls.append(on)
        return True
    monkeypatch.setattr(agent, "set_plug_relay", fake_relay)

    class FakeWs:
        def __init__(self, msgs): self.msgs = msgs
        def __aiter__(self): return self._gen()
        async def _gen(self):
            for m in self.msgs: yield json.dumps(m)
        async def send(self, data): sent.append(json.loads(data))

    await agent.listen_cloud(FakeWs([{"type": "relay_command", "machine_id": "m1", "on": True}]))
    assert relay_calls == [True] and "m1" in agent.pending_claims

    # Nobody starts the machine: once the grace window passes, power is cut and the cloud is told
    agent.ws = FakeWs([])
    agent.pending_claims["m1"]["grace_until"] = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=1)
    await agent.expire_unstarted_claims()
    assert relay_calls == [True, False] and not agent.pending_claims
    assert sent[0]["type"] == "grace_expired" and sent[0]["machine_id"] == "m1"

    # An explicit off command clears the claim
    agent.pending_claims["m1"] = {"grace_until": datetime.datetime.now(datetime.timezone.utc), "is_active_wash": False}
    await agent.listen_cloud(FakeWs([{"type": "relay_command", "machine_id": "m1", "on": False}]))
    assert relay_calls[-1] is False and not agent.pending_claims
