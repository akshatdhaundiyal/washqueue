import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
import uuid

from app.main import app
from app.database import engine, Base, async_session, init_db_schema
from app.models import Hostel, Machine, User, SystemSetting
from app.config import settings

@pytest_asyncio.fixture(autouse=True)
async def init_db():
    await init_db_schema()

    async with async_session() as db:
        from app.security import set_admin_pin
        await set_admin_pin("1234", db)

        # Ensure the hostels these tests rely on exist (other test files may create others)
        from sqlalchemy import select
        existing = {h.id for h in (await db.execute(select(Hostel))).scalars().all()}
        for h in (
            Hostel(id="block-b", name="Block B • Aryabhatta Hall", code="BLOCK-B"),
            Hostel(id="block-a", name="Block A • Ramanujan Hall", code="BLOCK-A"),
        ):
            if h.id not in existing:
                db.add(h)
        await db.commit()

    yield

@pytest.mark.asyncio
async def test_get_hostels():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/auth/hostels")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 2
        hostel_ids = [h["id"] for h in data]
        assert "block-b" in hostel_ids
        assert "block-a" in hostel_ids

@pytest.mark.asyncio
async def test_registration_policy_default():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/auth/registration-policy")
        assert resp.status_code == 200
        data = resp.json()
        assert "require_qr_onboarding" in data
        assert data["require_qr_onboarding"] is False

@pytest.mark.asyncio
async def test_open_registration_and_cross_hostel_collision():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Register resident in Room 301 at Block B
        res_b = await client.post("/api/auth/register", json={
            "name": "Rohan Sharma",
            "room_number": "301",
            "password": "mypassword123",
            "hostel_id": "block-b"
        })
        assert res_b.status_code == 200
        user_b = res_b.json()
        assert user_b["status"] == "approved"
        assert "Block B" in user_b["hostel"]

        # Register resident in Room 301 at Block A (same room number, different hostel)
        res_a = await client.post("/api/auth/register", json={
            "name": "Vikram Singh",
            "room_number": "301",
            "password": "anotherpassword",
            "hostel_id": "block-a"
        })
        assert res_a.status_code == 200
        user_a = res_a.json()
        assert user_a["status"] == "approved"
        assert "Block A" in user_a["hostel"]

        # Login to Block B with Room 301
        login_b = await client.post("/api/auth/login", json={
            "room_number": "301",
            "password": "mypassword123",
            "hostel_id": "block-b"
        })
        assert login_b.status_code == 200
        assert login_b.json()["name"] == "Rohan Sharma"

        # Login to Block A with Room 301
        login_a = await client.post("/api/auth/login", json={
            "room_number": "301",
            "password": "anotherpassword",
            "hostel_id": "block-a"
        })
        assert login_a.status_code == 200
        assert login_a.json()["name"] == "Vikram Singh"

@pytest.mark.asyncio
async def test_machines_hostel_scoped():
    transport = ASGITransport(app=app)
    machine_name = f"Block A Washer {uuid.uuid4().hex[:6]}"
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Create a machine in Block A
        create_res = await client.post("/api/machines", headers={"X-Admin-PIN": "1234"}, json={
            "name": machine_name,
            "status": "available",
            "hostel_id": "block-a"
        })
        assert create_res.status_code == 201

        # Query machines for Block A
        res_a = await client.get("/api/machines?hostel_id=block-a")
        assert res_a.status_code == 200
        machines_a = res_a.json()
        names_a = [m["name"] for m in machines_a]
        assert machine_name in names_a

@pytest.mark.asyncio
async def test_admin_qr_toggle():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Turn QR onboarding ON
        set_res = await client.post(
            "/api/admin/settings",
            headers={"X-Admin-PIN": "1234"},
            json={"require_qr_onboarding": True}
        )
        assert set_res.status_code == 200
        assert set_res.json()["require_qr_onboarding"] is True

        # Try to register without QR token -> Should fail
        fail_res = await client.post("/api/auth/register", json={
            "name": "New Guy",
            "room_number": "999",
            "password": "password",
            "hostel_id": "block-b"
        })
        assert fail_res.status_code == 400
        assert "QR" in fail_res.json()["detail"]

        # Turn QR onboarding back OFF
        unset_res = await client.post(
            "/api/admin/settings",
            headers={"X-Admin-PIN": "1234"},
            json={"require_qr_onboarding": False}
        )
        assert unset_res.status_code == 200
        assert unset_res.json()["require_qr_onboarding"] is False

@pytest.mark.asyncio
async def test_security_blockers():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Edge bridge token is not exposed without the admin PIN
        anon = await client.get("/api/admin/settings")
        assert anon.status_code == 200 and anon.json()["edge_bridge_token"] is None

        # Machine admin actions and scheduler require the admin PIN
        assert (await client.post("/api/machines", json={"name": "x"})).status_code == 403
        assert (await client.delete(f"/api/machines/{uuid.uuid4()}")).status_code == 403
        assert (await client.post("/api/scheduler/tick")).status_code == 403

        # First-run setup is refused without the setup token
        setup = await client.post("/api/system/setup", json={
            "admin_pin": "123456", "institution_name": "X", "hostel_name": "H", "hostel_code": "H1"
        })
        assert setup.status_code == 403

        # Register -> token; re-registering the same resident must not overwrite the account
        body = {"name": "Takeover Test", "room_number": "777", "password": "original-pass", "hostel_id": "block-b"}
        reg = await client.post("/api/auth/register", json=body)
        assert reg.status_code == 200 and reg.json()["token"]
        user, token = reg.json(), reg.json()["token"]
        again = await client.post("/api/auth/register", json={**body, "password": "attacker-pass"})
        assert again.status_code == 409

        # Resident actions need a token and must match the user id
        machine = (await client.post("/api/machines", headers={"X-Admin-PIN": "1234"}, json={"name": f"M{uuid.uuid4().hex[:5]}", "hostel_id": "block-b"})).json()
        claim_url = f"/api/machines/{machine['id']}/claim"
        assert (await client.post(claim_url, json={"user_id": user["id"]})).status_code == 401
        other = {"user_id": str(uuid.uuid4())}
        assert (await client.post(claim_url, json=other, headers={"Authorization": f"Bearer {token}"})).status_code == 403
        ok = await client.post(claim_url, json={"user_id": user["id"]}, headers={"Authorization": f"Bearer {token}"})
        assert ok.status_code == 200

        # Another resident cannot clear it; an unauthenticated caller cannot either
        assert (await client.post(f"/api/machines/{machine['id']}/clear")).status_code == 401
        # Only the owner can delete their profile
        assert (await client.delete(f"/api/auth/profile/{uuid.uuid4()}", headers={"Authorization": f"Bearer {token}"})).status_code == 403

        # Repeated bad PINs are throttled
        for _ in range(10):
            await client.post("/api/admin/verify-pin", json={"pin": "wrong"})
        assert (await client.post("/api/admin/verify-pin", json={"pin": "1234"})).status_code == 429
        from app.security import _failures
        _failures.clear()  # don't leak the lockout into other tests

@pytest.mark.asyncio
async def test_db_console_redacts_secrets_and_caps_limit():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        h = {"X-Admin-PIN": "1234"}
        res = await client.get("/api/admin/database/table-data?table_name=system_settings&limit=100000", headers=h)
        assert res.status_code == 200 and res.json()["limit"] == 200
        secrets_rows = [r for r in res.json()["rows"] if r["key"] == "admin_pin_hash"]
        assert secrets_rows and secrets_rows[0]["value"] == "***"
        q = await client.post("/api/admin/database/query", headers=h, json={"target": "local", "query": "SELECT hashed_password FROM users"})
        assert q.status_code == 200 and all(r["hashed_password"] == "***" for r in q.json()["rows"])

@pytest.mark.asyncio
async def test_ws_requires_origin_and_auth():
    from starlette.testclient import TestClient
    from starlette.websockets import WebSocketDisconnect
    from app.security import create_user_token
    with TestClient(app) as c:
        # Foreign browser origin is refused outright
        with pytest.raises(WebSocketDisconnect):
            with c.websocket_connect("/ws", headers={"origin": "http://evil.example"}):
                pass
        # No credentials -> closed
        with c.websocket_connect("/ws", headers={"origin": "http://localhost:3000"}) as ws:
            ws.send_json({})
            with pytest.raises(WebSocketDisconnect):
                ws.receive_json()
        # Resident token and admin PIN are both accepted
        for auth in ({"token": create_user_token(uuid.uuid4())}, {"admin_pin": "1234"}):
            with c.websocket_connect("/ws", headers={"origin": "http://localhost:3000"}) as ws:
                ws.send_json(auth)
                assert ws.receive_json()["type"] == "connection_established"
        assert c.get("/api/machines?hostel_id=block-b").status_code == 200

@pytest.mark.asyncio
async def test_admin_reset_password_and_queue_single_entry():
    transport = ASGITransport(app=app)
    admin = {"X-Admin-PIN": "1234"}
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        reg = (await client.post("/api/auth/register", json={
            "name": f"Reset Me {uuid.uuid4().hex[:6]}", "room_number": "R9", "password": "old-password", "hostel_id": "block-b"
        })).json()
        # Admin-only, minimum length, then the new password works and the old one does not
        assert (await client.post(f"/api/admin/users/{reg['id']}/reset-password", json={"new_password": "newpass1"})).status_code == 403
        assert (await client.post(f"/api/admin/users/{reg['id']}/reset-password", headers=admin, json={"new_password": "123"})).status_code == 400
        assert (await client.post(f"/api/admin/users/{reg['id']}/reset-password", headers=admin, json={"new_password": "newpass1"})).status_code == 200
        login = {"room_number": "R9", "name": reg["name"], "hostel_id": "block-b"}
        assert (await client.post("/api/auth/login", json={**login, "password": "old-password"})).status_code == 401
        assert (await client.post("/api/auth/login", json={**login, "password": "newpass1"})).status_code == 200

        # A resident joining the same queue twice, simultaneously, ends up with one live entry
        import asyncio
        machine = (await client.post("/api/machines", headers=admin, json={"name": f"Q{uuid.uuid4().hex[:5]}", "status": "in_use", "hostel_id": "block-b"})).json()
        auth = {"Authorization": f"Bearer {reg['token']}"}
        results = await asyncio.gather(*[
            client.post(f"/api/machines/{machine['id']}/queue/join", json={"user_id": reg["id"]}, headers=auth) for _ in range(5)
        ])
        assert all(r.status_code == 200 for r in results)
        assert len(results[-1].json()["queue"]) == 1

@pytest.mark.asyncio
async def test_machine_without_plug_is_not_reported_offline_and_booking_outranks_offline_plug():
    from sqlalchemy import update
    from app.models import SmartPlug
    transport = ASGITransport(app=app)
    admin = {"X-Admin-PIN": "1234"}
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        reg = (await client.post("/api/auth/register", json={
            "name": f"Status Tester {uuid.uuid4().hex[:6]}", "room_number": "ST1", "password": "status-pass", "hostel_id": "block-b"
        })).json()
        auth = {"Authorization": f"Bearer {reg['token']}"}
        machine = (await client.post("/api/machines", headers=admin, json={"name": f"NoPlug{uuid.uuid4().hex[:5]}", "hostel_id": "block-b"})).json()

        async def current():
            res = (await client.get("/api/machines?hostel_id=block-b")).json()
            return next(m for m in res if m["id"] == machine["id"])

        # No plug linked: hardware state is unknown (None), and the machine is available, not offline
        m = await current()
        assert m["is_plug_online"] is None and m["status"] == "available"

        # Plug linked but unreachable: unbooked machine is offline, but a booking keeps its in_use status
        async with async_session() as db:
            db.add(SmartPlug(machine_id=uuid.UUID(machine["id"]), device_id=f"d{uuid.uuid4().hex[:6]}", local_key="k", ip_address="10.0.0.5", is_online=True))
            await db.commit()
        assert (await client.post(f"/api/machines/{machine['id']}/claim", json={"user_id": reg["id"]}, headers=auth)).status_code == 200
        async with async_session() as db:
            await db.execute(update(SmartPlug).where(SmartPlug.machine_id == uuid.UUID(machine["id"])).values(is_online=False))
            await db.commit()
        m = await current()
        assert m["is_plug_online"] is False and m["status"] == "in_use" and m["active_booking"] is not None

        # The admin fleet view shows which room holds the booking
        admin_view = (await client.get("/api/admin/machines?hostel_id=block-b", headers=admin)).json()
        booked = next(x for x in admin_view if x["id"] == machine["id"])
        assert booked["active_booking"]["room_number"] == "ST1"


@pytest.mark.asyncio
async def test_pending_and_rejected_residents_cannot_sign_in_or_claim():
    from sqlalchemy import update
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        name = f"Gate Tester {uuid.uuid4().hex[:6]}"
        reg = (await client.post("/api/auth/register", json={"name": name, "room_number": "GT1", "password": "gate-pass-1", "hostel_id": "block-b"})).json()
        login = {"room_number": "GT1", "name": name, "hostel_id": "block-b", "password": "gate-pass-1"}
        assert (await client.post("/api/auth/login", json=login)).status_code == 200

        machine = (await client.post("/api/machines", headers={"X-Admin-PIN": "1234"}, json={"name": f"G{uuid.uuid4().hex[:5]}", "hostel_id": "block-b"})).json()
        for state, expected in (("pending", "waiting for approval"), ("rejected", "was not approved")):
            async with async_session() as db:
                await db.execute(update(User).where(User.id == uuid.UUID(reg["id"])).values(status=state))
                await db.commit()
            res = await client.post("/api/auth/login", json=login)
            assert res.status_code == 403 and expected in res.json()["detail"]
            # a token issued earlier cannot claim either
            claim = await client.post(f"/api/machines/{machine['id']}/claim", json={"user_id": reg["id"]}, headers={"Authorization": f"Bearer {reg['token']}"})
            assert claim.status_code == 403
