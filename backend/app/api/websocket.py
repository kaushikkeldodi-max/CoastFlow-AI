import asyncio
import json
import logging
from datetime import datetime, timezone
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.services.websocket_manager import trucks_ws_manager, vessels_ws_manager, ws_manager

logger = logging.getLogger("coastflow.api.ws")
router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws")
@router.websocket("/api/ws/stream")
async def websocket_stream_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time marine traffic, AIS streaming, and coastal telemetry.
    Supports client commands like:
      - {"type": "ping"} -> replies {"type": "pong", ...}
      - {"type": "subscribe", "channel": "ais"} -> subscribes to stream
    """
    await ws_manager.connect(websocket)

    # Send initial welcome and connection ack
    await websocket.send_text(
        json.dumps({
            "type": "connection_ack",
            "message": "Connected to CoastFlow AI real-time stream",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
    )

    try:
        while True:
            raw_text = await websocket.receive_text()
            try:
                data = json.loads(raw_text)
            except json.JSONDecodeError:
                data = {"raw": raw_text}

            msg_type = data.get("type", "message")
            if msg_type == "ping":
                await websocket.send_text(
                    json.dumps({
                        "type": "pong",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    })
                )
            elif msg_type == "simulate_feed":
                # Helper to test live AIS packet streaming for frontend development
                sample_packet = {
                    "type": "ais_position_report",
                    "mmsi": data.get("mmsi", "367123456"),
                    "ship_name": data.get("ship_name", "PACIFIC TRACER"),
                    "latitude": 37.7749,
                    "longitude": -122.4194,
                    "speed_knots": 14.2,
                    "heading": 245,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
                await websocket.send_text(json.dumps(sample_packet))
            else:
                # Echo receipt
                await websocket.send_text(
                    json.dumps({
                        "type": "ack",
                        "received": data,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    })
                )

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        ws_manager.disconnect(websocket)


@router.websocket("/ws/vessels")
async def websocket_vessels_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint broadcasting real-time vessel position updates
    (from AISStream.io or the fallback Mumbai/JNPT simulator).
    """
    from app.services.ais_service import ais_service

    await vessels_ws_manager.connect(websocket)
    await websocket.send_text(
        json.dumps({
            "type": "connection_ack",
            "channel": "vessels",
            "mode": ais_service.mode,
            "message": "Subscribed to CoastFlow AI live vessel positions",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
    )

    try:
        while True:
            raw_text = await websocket.receive_text()
            try:
                data = json.loads(raw_text)
            except json.JSONDecodeError:
                data = {"raw": raw_text}

            if data.get("type") == "ping":
                await websocket.send_text(
                    json.dumps({
                        "type": "pong",
                        "mode": ais_service.mode,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    })
                )
    except WebSocketDisconnect:
        vessels_ws_manager.disconnect(websocket)
    except Exception as exc:
        logger.error("Vessels WebSocket error: %s", exc)
        vessels_ws_manager.disconnect(websocket)


@router.websocket("/ws/trucks")
async def websocket_trucks_endpoint(websocket: WebSocket):
    """Broadcast live inland truck simulator updates."""
    from app.services.truck_service import truck_service

    await trucks_ws_manager.connect(websocket)
    await websocket.send_text(json.dumps({
        "type": "connection_ack",
        "channel": "trucks",
        "mode": "simulator",
        "message": "Subscribed to CoastFlow AI inland truck positions",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }))
    try:
        while True:
            data = json.loads(await websocket.receive_text())
            if data.get("type") == "ping":
                await websocket.send_text(json.dumps({
                    "type": "pong",
                    "mode": "simulator",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }))
    except WebSocketDisconnect:
        trucks_ws_manager.disconnect(websocket)
    except Exception as exc:
        logger.error("Trucks WebSocket error: %s", exc)
        trucks_ws_manager.disconnect(websocket)

