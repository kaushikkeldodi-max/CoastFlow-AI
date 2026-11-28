"""Background service for ingesting live AIS data from AISStream.io
with an automatic fallback vessel movement simulator for Mumbai / JNPT.
"""

import asyncio
import json
import logging
import math
import random
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import websockets
from sqlalchemy import desc, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.config import settings
from app.db.database import async_session_maker
from app.db.models import Alert, Vessel, WeatherEvent, make_point
from app.services.risk_service import (
    RollingAnomalyDetector,
    alert_cooldown_cutoff,
    risk_reason,
    risk_severity,
    score_weather_risk,
)
from app.services.websocket_manager import vessels_ws_manager

logger = logging.getLogger("coastflow.ais_service")

AISSTREAM_WS_URL = "wss://stream.aisstream.io/v0/stream"

# Bounding box around Mumbai Harbour / JNPT (Nhava Sheva) and Arabian Sea approach
# Format required by AISStream.io: [[lat_min, lon_min], [lat_max, lon_max]]
MUMBAI_JNPT_BOUNDING_BOX = [[18.60, 72.40], [19.25, 73.25]]

PLACEHOLDER_KEYS = {"", "your_aisstream_api_key_here", "changeme"}


def _is_valid_api_key(api_key: str) -> bool:
    return bool(api_key and api_key.strip() not in PLACEHOLDER_KEYS)


def _normalize_heading(raw_heading: Any, cog: Any) -> Optional[float]:
    """Normalize AIS TrueHeading (511 = unavailable) or fallback to COG."""
    for candidate in (raw_heading, cog):
        if candidate is None:
            continue
        try:
            val = float(candidate)
            if 0.0 <= val <= 360.0:
                return round(val, 2)
        except (TypeError, ValueError):
            continue
    return None


def _normalize_speed(raw_speed: Any) -> Optional[float]:
    """Normalize AIS Speed Over Ground (SOG >= 0, 102.3 = unavailable)."""
    if raw_speed is None:
        continue_val = None
    else:
        try:
            val = float(raw_speed)
            continue_val = round(val, 2) if 0.0 <= val < 102.0 else None
        except (TypeError, ValueError):
            continue_val = None
    return continue_val


def parse_ais_position_report(raw_message: str) -> Optional[Dict[str, Any]]:
    """Parse an AISStream.io PositionReport JSON message into a normalized vessel dict."""
    try:
        payload = json.loads(raw_message)
    except json.JSONDecodeError:
        return None

    if payload.get("MessageType") != "PositionReport":
        return None

    meta = payload.get("MetaData") or {}
    report = (payload.get("Message") or {}).get("PositionReport") or {}

    mmsi = meta.get("MMSI") or report.get("UserID")
    lat = report.get("Latitude") if report.get("Latitude") is not None else meta.get("latitude")
    lon = report.get("Longitude") if report.get("Longitude") is not None else meta.get("longitude")

    if mmsi is None or lat is None or lon is None:
        return None

    try:
        lat_f = float(lat)
        lon_f = float(lon)
    except (TypeError, ValueError):
        return None

    # Validate coordinate bounds
    if not (-90.0 <= lat_f <= 90.0 and -180.0 <= lon_f <= 180.0):
        return None

    mmsi_str = str(mmsi).strip()
    raw_name = (meta.get("ShipName") or "").strip()
    name = raw_name if raw_name else f"VESSEL-{mmsi_str}"

    speed = _normalize_speed(report.get("Sog"))
    heading = _normalize_heading(report.get("TrueHeading"), report.get("Cog"))

    return {
        "mmsi": mmsi_str,
        "name": name,
        "lat": round(lat_f, 6),
        "lon": round(lon_f, 6),
        "speed": speed,
        "heading": heading,
        "destination_port": "JNPT / Mumbai",
        "last_updated": datetime.now(timezone.utc),
    }


async def upsert_vessel(vessel_data: Dict[str, Any]) -> None:
    """Upsert vessel position and kinematics into the PostgreSQL/PostGIS vessels table."""
    now = vessel_data.get("last_updated") or datetime.now(timezone.utc)
    lat = vessel_data["lat"]
    lon = vessel_data["lon"]

    values = {
        "name": vessel_data["name"],
        "mmsi": vessel_data["mmsi"],
        "lat": lat,
        "lon": lon,
        "location": make_point(lon, lat),
        "speed": vessel_data.get("speed"),
        "heading": vessel_data.get("heading"),
        "destination_port": vessel_data.get("destination_port"),
        "last_updated": now,
    }

    stmt = pg_insert(Vessel).values(**values)
    stmt = stmt.on_conflict_do_update(
        index_elements=[Vessel.mmsi],
        set_={
            "name": stmt.excluded.name,
            "lat": stmt.excluded.lat,
            "lon": stmt.excluded.lon,
            "location": stmt.excluded.location,
            "speed": stmt.excluded.speed,
            "heading": stmt.excluded.heading,
            "last_updated": stmt.excluded.last_updated,
        },
    )

    try:
        async with async_session_maker() as session:
            async with session.begin():
                await session.execute(stmt)
    except Exception as exc:
        logger.warning(f"Database upsert skipped for MMSI {vessel_data['mmsi']}: {exc}")


async def broadcast_vessel_update(vessel_data: Dict[str, Any], source: str) -> None:
    """Broadcast a normalized vessel update to all /ws/vessels subscribers."""
    last_updated = vessel_data.get("last_updated")
    timestamp_str = (
        last_updated.isoformat()
        if isinstance(last_updated, datetime)
        else datetime.now(timezone.utc).isoformat()
    )

    message = {
        "type": "vessel_update",
        "source": source,
        "vessel": {
            "mmsi": vessel_data["mmsi"],
            "name": vessel_data["name"],
            "lat": vessel_data["lat"],
            "lon": vessel_data["lon"],
            "speed": vessel_data.get("speed"),
            "heading": vessel_data.get("heading"),
            "destination_port": vessel_data.get("destination_port"),
            "last_updated": timestamp_str,
        },
    }
    await vessels_ws_manager.broadcast(message)


class SimulatedFleet:
    """Fallback simulator generating realistic vessel movements around Mumbai / JNPT."""

    @staticmethod
    def _is_demo_water(lat: float, lon: float) -> bool:
        """Keep demo vessels in real sea/harbour corridors, away from Mumbai land mass.

        Mumbai peninsula occupies roughly lon 72.77-72.90 for lat 18.87-19.08.
        Water zones are defined to avoid that land mass entirely.

        This is only for the fallback simulator. Live AIS coordinates are stored
        exactly as received and are never altered by this check.
        """
        # Open Arabian Sea west of Mumbai peninsula (safely clear of land)
        western_approach = 18.68 <= lat <= 19.10 and 72.50 <= lon <= 72.76

        # Southern sea approach corridor (south of Colaba / south Mumbai tip)
        southern_approach = 18.68 <= lat <= 18.88 and 72.76 < lon <= 72.97

        # Mumbai Harbour — the water body east of Mumbai island and west of Nhava Sheva
        mumbai_harbour = 18.87 <= lat <= 18.99 and 72.84 <= lon <= 72.96

        # JNPT / Nhava Sheva harbour and approach channel
        jnpt_harbour = 18.84 <= lat <= 18.98 and 72.94 <= lon <= 73.08

        return western_approach or southern_approach or mumbai_harbour or jnpt_harbour

    def __init__(self) -> None:
        self.vessels: List[Dict[str, Any]] = [
            {
                # Arabian Sea western approach — clearly in open sea
                "mmsi": "419001234",
                "name": "MV SAHYADRI EXPRESS",
                "lat": 18.8600,
                "lon": 72.7200,
                "speed": 13.5,
                "heading": 75.0,  # heading east toward Mumbai Harbour
                "destination_port": "Jawaharlal Nehru Port (JNPT / Nhava Sheva)",
            },
            {
                # Mumbai Harbour — between Mumbai island and Nhava Sheva
                "mmsi": "419002567",
                "name": "MSC NHAVA SHEVA",
                "lat": 18.9150,
                "lon": 72.8900,
                "speed": 9.8,
                "heading": 95.0,  # heading east toward JNPT
                "destination_port": "NSICT / DP World Nhava Sheva",
            },
            {
                # Southern Arabian Sea approach
                "mmsi": "419003890",
                "name": "SCI RATNAGIRI",
                "lat": 18.8000,
                "lon": 72.6800,
                "speed": 15.2,
                "heading": 50.0,  # northeast toward harbour
                "destination_port": "Mumbai Port (MbPA / Indira Dock)",
            },
            {
                # Open Arabian Sea — well clear of Mumbai peninsula
                "mmsi": "419004112",
                "name": "MT ARABIAN PRIDE",
                "lat": 18.7500,
                "lon": 72.6000,
                "speed": 11.4,
                "heading": 55.0,  # northeast toward Mumbai
                "destination_port": "BMCT (Bharat Mumbai Container Terminals)",
            },
            {
                # JNPT harbour channel — confirmed water
                "mmsi": "419005445",
                "name": "TUG URAN STAR",
                "lat": 18.9300,
                "lon": 72.9550,
                "speed": 6.5,
                "heading": 200.0,
                "destination_port": "Jawaharlal Nehru Port (JNPT / Nhava Sheva)",
            },
            {
                # Southern sea approach, heading toward Mumbai Harbour
                "mmsi": "419006778",
                "name": "MAERSK KONKAN",
                "lat": 18.8300,
                "lon": 72.7400,
                "speed": 14.0,
                "heading": 60.0,  # northeast toward harbour
                "destination_port": "Mumbai Port (MbPA / Indira Dock)",
            },
        ]

    def step(self, dt_seconds: float = 3.0) -> List[Dict[str, Any]]:
        """Advance each simulated vessel along its heading and keep within harbour bounds."""
        now = datetime.now(timezone.utc)
        updates: List[Dict[str, Any]] = []

        for vessel in self.vessels:
            # Convert speed (knots) -> degrees per second (~1 knot = 1.852 km/h, 1 deg ~ 111 km)
            speed_knots = vessel["speed"]
            km_per_sec = (speed_knots * 1.852) / 3600.0
            deg_step = (km_per_sec * dt_seconds) / 111.0 * 8.0  # slight time-scale for demo visibility

            heading_rad = math.radians(vessel["heading"])
            d_lat = deg_step * math.cos(heading_rad)
            d_lon = deg_step * math.sin(heading_rad) / math.cos(math.radians(vessel["lat"]))

            new_lat = vessel["lat"] + d_lat
            new_lon = vessel["lon"] + d_lon

            # Reject land/out-of-corridor positions and turn the vessel back
            # toward the simulated sea lane. This prevents the demo marker from
            # appearing on the map's land surface.
            if not self._is_demo_water(new_lat, new_lon):
                vessel["heading"] = (vessel["heading"] + 165.0 + random.uniform(-12.0, 12.0)) % 360.0
                new_lat = vessel["lat"]
                new_lon = vessel["lon"]
            else:
                vessel["heading"] = (vessel["heading"] + random.uniform(-4.0, 4.0)) % 360.0

            vessel["speed"] = round(
                max(2.0, min(18.0, vessel["speed"] + random.uniform(-0.3, 0.3))), 2
            )
            vessel["lat"] = round(new_lat, 6)
            vessel["lon"] = round(new_lon, 6)
            vessel["heading"] = round(vessel["heading"], 2)

            updates.append({**vessel, "last_updated": now})

        return updates


class AISStreamService:
    """Manages the AISStream.io background ingestion task with fallback simulation."""

    def __init__(self) -> None:
        self._task: Optional[asyncio.Task] = None
        self._simulator = SimulatedFleet()
        self.mode: str = "initializing"
        self._latest_vessels: Dict[str, Dict[str, Any]] = {}
        self._anomaly_detector = RollingAnomalyDetector()

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._run(), name="ais-stream-worker")
            logger.info("AIS background service started.")

    async def stop(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            logger.info("AIS background service stopped.")

    async def _run(self) -> None:
        api_key = settings.AISSTREAM_API_KEY

        if not _is_valid_api_key(api_key):
            logger.warning(
                "AISSTREAM_API_KEY is not configured. Running in fallback vessel simulator mode."
            )
            await self._run_simulator_loop()
            return

        # Attempt live AISStream.io connection; fall back to simulator on failure
        while True:
            try:
                await self._connect_and_stream(api_key)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.error(
                    f"AISStream.io connection failed ({exc}). "
                    "Running fallback simulator for 30s before retrying..."
                )
                await self._run_simulator_loop(max_cycles=10)

    async def _connect_and_stream(self, api_key: str) -> None:
        subscribe_payload = {
            "APIKey": api_key,
            "BoundingBoxes": [MUMBAI_JNPT_BOUNDING_BOX],
            "FilterMessageTypes": ["PositionReport"],
        }

        logger.info("Connecting to AISStream.io WebSocket...")
        async with websockets.connect(AISSTREAM_WS_URL, ping_interval=20, ping_timeout=20) as ws:
            await ws.send(json.dumps(subscribe_payload))
            self.mode = "aisstream"
            logger.info(
                f"Subscribed to AISStream.io for Mumbai/JNPT bbox {MUMBAI_JNPT_BOUNDING_BOX}"
            )

            async for raw_message in ws:
                vessel_data = parse_ais_position_report(raw_message)
                if not vessel_data:
                    continue
                await self._process_vessel_update(vessel_data, source="aisstream")

    async def _run_simulator_loop(self, max_cycles: Optional[int] = None) -> None:
        self.mode = "simulator"
        cycle = 0
        interval_seconds = 3.0

        while max_cycles is None or cycle < max_cycles:
            updates = self._simulator.step(dt_seconds=interval_seconds)
            for vessel_data in updates:
                await self._process_vessel_update(vessel_data, source="simulator")
            cycle += 1
            await asyncio.sleep(interval_seconds)

    async def _process_vessel_update(self, vessel_data: Dict[str, Any], source: str) -> None:
        """Persist, score, alert, and broadcast one normalized vessel update."""
        self._latest_vessels[str(vessel_data["mmsi"])] = vessel_data
        anomaly = self._anomaly_detector.observe(vessel_data, self._latest_vessels.values())
        await upsert_vessel(vessel_data)
        await self._score_and_create_alert(vessel_data, anomaly)
        await broadcast_vessel_update(vessel_data, source=source)

    async def _score_and_create_alert(self, vessel_data: Dict[str, Any], anomaly: dict) -> None:
        """Combine behavior and active weather risk and create a deduplicated alert."""
        try:
            now = vessel_data.get("last_updated") or datetime.now(timezone.utc)
            async with async_session_maker() as session:
                weather_events = (
                    await session.execute(
                        select(WeatherEvent).where(
                            WeatherEvent.start_time <= now,
                            or_(WeatherEvent.end_time.is_(None), WeatherEvent.end_time >= now),
                        )
                    )
                ).scalars().all()
                weather = score_weather_risk(weather_events, anomaly["route_points"], now)
                risk_score = max(float(anomaly["score"]), float(weather["score"]))
                if risk_score < settings.RISK_ALERT_THRESHOLD:
                    return

                vessel = (
                    await session.execute(
                        select(Vessel).where(Vessel.mmsi == str(vessel_data["mmsi"]))
                    )
                ).scalar_one_or_none()
                if vessel is None:
                    return

                recent_alert = (
                    await session.execute(
                        select(Alert)
                        .where(
                            Alert.related_vessel_id == vessel.id,
                            Alert.type == "vessel_risk",
                            Alert.resolved.is_(False),
                            Alert.created_at >= alert_cooldown_cutoff(),
                        )
                        .order_by(desc(Alert.created_at))
                        .limit(1)
                    )
                ).scalar_one_or_none()
                if recent_alert is not None:
                    return

                reason = risk_reason(anomaly, weather)
                alert = Alert(
                    type="vessel_risk",
                    severity=risk_severity(risk_score),
                    description=(
                        f"Risk score {risk_score:.0f}/100 for {vessel_data['name']}. {reason}"
                    ),
                    related_vessel_id=vessel.id,
                )
                session.add(alert)
                await session.commit()
                await vessels_ws_manager.broadcast({
                    "type": "risk_alert",
                    "alert": {
                        "id": str(alert.id),
                        "mmsi": str(vessel_data["mmsi"]),
                        "score": risk_score,
                        "severity": alert.severity,
                        "reason": reason,
                    },
                })
        except Exception as exc:
            # Risk scoring must not stop the AIS ingestion loop when the DB is unavailable.
            logger.warning("Risk scoring skipped for MMSI %s: %s", vessel_data["mmsi"], exc)


ais_service = AISStreamService()

