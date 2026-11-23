import asyncio
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi import status
from app.websocket_manager import ws_manager
from app.config import settings
from app.database import async_session
from app.security import verify_user_token, verify_admin_pin, is_rate_limited, record_failure


logger = logging.getLogger("washqueue-ws-router")
router = APIRouter(tags=["websocket"])

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time live machine state broadcasts over local LAN.
    """
    # Browsers always send Origin; reject cross-site pages, allow non-browser clients (no Origin)
    origin = websocket.headers.get("origin")
    allowed = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    if origin and origin not in allowed:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    await websocket.accept()
    # First message must authenticate: {"token": <resident token>} or {"admin_pin": <pin>}
    ip = websocket.client.host if websocket.client else "unknown"
    try:
        first = await asyncio.wait_for(websocket.receive_json(), timeout=5)
        authed = bool(verify_user_token(first.get("token")))
        pin = first.get("admin_pin")
        if not authed and pin and not is_rate_limited(f"pin:{ip}"):
            async with async_session() as db:
                authed = await verify_admin_pin(pin, db)
            if not authed:
                record_failure(f"pin:{ip}")
    except Exception:
        authed = False
    if not authed:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    await ws_manager.connect(websocket)
    try:
        # Send initial connected handshake acknowledgment
        await websocket.send_json({
            "type": "connection_established",
            "message": "Connected to WashQueue Local Edge WebSocket broadcast."
        })
        while True:
            # Keep socket alive and receive client pings/messages
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        ws_manager.disconnect(websocket)
