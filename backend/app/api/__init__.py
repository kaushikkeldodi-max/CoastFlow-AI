"""API Router package for CoastFlow AI.

Provides ETA prediction, demand forecasting, and scenario simulation endpoints.
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Literal
import uuid

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import desc, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..models.eta_predictor import predict_delay
from ..models.demand_forecast import get_forecast_json
from ..db.database import get_db
from ..config import settings
from ..db.models import Alert, Cargo, CargoEvidenceImage, Contact, Message, Port, Truck, Vessel, Warehouse, WeatherEvent
from ..models.eta_predictor import predict_delay
from ..services.risk_service import score_weather_risk
from ..services.emissions_service import (
    ASSUMED_TRUCK_CARGO_TONNES,
    ASSUMED_VESSEL_CARGO_TONNES,
    ROAD_FACTOR_G_PER_TONNE_KM,
    SEA_FACTOR_G_PER_TONNE_KM,
    emissions_avoided_kg,
    truck_daily_emissions_kg,
    vessel_daily_emissions_kg,
)
from ..services.simulation_service import run_simulation

router = APIRouter()

class EtaRequest(BaseModel):
    vessel_id: int


class SimulationRequest(BaseModel):
    scenario_type: Literal[
        "cyclone",
        "port_closure",
        "crane_failure",
        "vessel_bunching",
        "demand_spike",
    ]
    parameters: Dict[str, Any] = Field(default_factory=dict)


class AlertExplanationRequest(BaseModel):
    question: str = "Explain why this alert was triggered and what the operator should consider doing."
    messages: list[Dict[str, str]] = Field(default_factory=list)


class ThreadMessageRequest(BaseModel):
    contact_id: str
    message_text: str = Field(min_length=1, max_length=4000)


class CargoCreateRequest(BaseModel):
    type: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    quantity: int = Field(default=1, ge=1)
    unit: str = Field(default="units", max_length=50)
    weight: float = Field(gt=0)
    container_id: str | None = Field(default=None, max_length=100)
    seal_number: str | None = Field(default=None, max_length=100)
    high_value: bool = False
    destination_warehouse_id: str | None = None


class RouteOptimizeRequest(BaseModel):
    origin_name: str = Field(min_length=1, max_length=120)
    destination_name: str = Field(min_length=1, max_length=120)
    origin_lat: float = Field(ge=-90, le=90)
    origin_lon: float = Field(ge=-180, le=180)
    destination_lat: float = Field(ge=-90, le=90)
    destination_lon: float = Field(ge=-180, le=180)
    speed_knots: float = Field(default=12, gt=0, le=60)


EVIDENCE_UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads" / "cargo"
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_EVIDENCE_IMAGE_BYTES = 8 * 1024 * 1024


def _contact_payload(contact: Contact) -> dict:
    return {
        "id": str(contact.id),
        "name": contact.name,
        "role": contact.role,
        "organization": contact.organization,
        "phone": contact.phone,
        "email": contact.email,
        "port_id": str(contact.port_id) if contact.port_id else None,
    }


def _message_payload(message: Message, contact: Contact) -> dict:
    return {
        "id": str(message.id),
        "alert_id": str(message.alert_id),
        "contact_id": str(message.contact_id),
        "message_text": message.message_text,
        "created_at": message.created_at.isoformat() if message.created_at else None,
        "contact": {"name": contact.name, "role": contact.role, "organization": contact.organization},
    }


def _cargo_payload(cargo: Cargo) -> dict:
    return {
        "id": str(cargo.id),
        "vessel_id": str(cargo.vessel_id),
        "type": cargo.type,
        "description": cargo.description,
        "quantity": cargo.quantity,
        "unit": cargo.unit,
        "weight": cargo.weight,
        "container_id": cargo.container_id,
        "seal_number": cargo.seal_number,
        "high_value": cargo.high_value,
        "status": cargo.status,
        "destination_warehouse_id": str(cargo.destination_warehouse_id) if cargo.destination_warehouse_id else None,
        "images": [
            {
                "id": str(image.id),
                "filename": image.filename,
                "content_type": image.content_type,
                "file_size": image.file_size,
                "created_at": image.created_at.isoformat() if image.created_at else None,
                "url": f"/uploads/cargo/{image.storage_path}",
            }
            for image in cargo.evidence_images
        ],
    }

@router.post("/api/predict/eta")
async def predict_eta(request: EtaRequest):
    try:
        result = predict_delay(request.vessel_id)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/metrics/emissions")
async def emissions_metrics(db: AsyncSession = Depends(get_db)):
    vessels = (await db.execute(select(Vessel))).scalars().all()
    trucks = (await db.execute(select(Truck))).scalars().all()
    sea_kg = sum(vessel_daily_emissions_kg(vessel.speed) for vessel in vessels)
    road_kg = sum(truck_daily_emissions_kg(truck.speed) for truck in trucks)
    return {
        "total_emissions_kg_today": round(sea_kg + road_kg, 1),
        "emissions_by_mode": {"sea": round(sea_kg, 1), "road": round(road_kg, 1)},
        "emissions_avoided_kg": emissions_avoided_kg(),
        "is_estimate": True,
        "assumptions": {
            "sea_factor_g_per_tonne_km": SEA_FACTOR_G_PER_TONNE_KM,
            "road_factor_g_per_tonne_km": ROAD_FACTOR_G_PER_TONNE_KM,
            "vessel_cargo_tonnes": ASSUMED_VESSEL_CARGO_TONNES,
            "truck_cargo_tonnes": ASSUMED_TRUCK_CARGO_TONNES,
        },
    }


@router.post("/api/routes/optimize")
async def optimize_route(request: RouteOptimizeRequest):
    """Calculate a road route for inland movement using OSRM."""
    url = (
        f"{settings.ROUTING_SERVICE_URL}/"
        f"{request.origin_lon},{request.origin_lat};"
        f"{request.destination_lon},{request.destination_lat}"
    )
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                url,
                params={"overview": "full", "geometries": "geojson", "steps": "false"},
            )
        response.raise_for_status()
        payload = response.json()
        route = payload.get("routes", [None])[0]
        coordinates = (route or {}).get("geometry", {}).get("coordinates", [])
        if not route or len(coordinates) < 2:
            raise ValueError("No route geometry was returned")
        waypoints = [{"lat": float(lat), "lon": float(lon)} for lon, lat in coordinates]
        distance_km = float(route["distance"]) / 1000
        duration_hours = float(route["duration"]) / 3600
        return {
            "origin": request.origin_name,
            "destination": request.destination_name,
            "distance_km": round(distance_km, 1),
            "distance_miles": round(distance_km * 0.621371, 1),
            "estimated_hours": round(duration_hours, 2),
            "speed_knots": request.speed_knots,
            "waypoints": waypoints,
            "source": "OSRM road routing",
            "note": "Estimate only. Confirm vehicle restrictions, permits, road conditions, and driver instructions before dispatch.",
        }
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=502, detail=f"Route optimization unavailable: {exc}") from exc

@router.get("/api/forecast/demand/{warehouse_id}")
async def get_demand_forecast(warehouse_id: int):
    try:
        return get_forecast_json(warehouse_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/simulate")
async def simulate_scenario(
    request: SimulationRequest,
    db: AsyncSession = Depends(get_db),
):
    """Run an isolated what-if scenario against the current operational state."""
    try:
        vessels = (await db.execute(select(Vessel))).scalars().all()
        ports = (await db.execute(select(Port))).scalars().all()
        warehouses = (await db.execute(select(Warehouse))).scalars().all()
        weather_events = (await db.execute(select(WeatherEvent))).scalars().all()
        return run_simulation(
            scenario_type=request.scenario_type,
            parameters=request.parameters,
            vessels=vessels,
            ports=ports,
            warehouses=warehouses,
            weather_events=weather_events,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {exc}") from exc


def _alert_payload(alert: Alert, vessel: Vessel | None) -> dict:
    return {
        "id": str(alert.id),
        "type": alert.type,
        "severity": alert.severity,
        "description": alert.description,
        "resolved": alert.resolved,
        "created_at": alert.created_at.isoformat() if alert.created_at else None,
        "vessel": {
            "mmsi": vessel.mmsi,
            "name": vessel.name,
            "lat": vessel.lat,
            "lon": vessel.lon,
            "speed": vessel.speed,
            "heading": vessel.heading,
            "destination_port": vessel.destination_port,
        } if vessel else None,
    }


@router.get("/api/alerts")
async def list_alerts(db: AsyncSession = Depends(get_db)):
    alerts = (
        await db.execute(
            select(Alert)
            .where(Alert.resolved.is_(False))
            .order_by(desc(Alert.created_at))
            .limit(50)
        )
    ).scalars().all()
    vessel_ids = {alert.related_vessel_id for alert in alerts if alert.related_vessel_id}
    vessels = {}
    if vessel_ids:
        vessel_rows = (await db.execute(select(Vessel).where(Vessel.id.in_(vessel_ids)))).scalars().all()
        vessels = {vessel.id: vessel for vessel in vessel_rows}
    return [_alert_payload(alert, vessels.get(alert.related_vessel_id)) for alert in alerts]


@router.get("/api/contacts")
async def list_contacts(
    role: str | None = None,
    organization: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(Contact).order_by(Contact.organization, Contact.name)
    if role:
        query = query.where(Contact.role == role)
    if organization:
        query = query.where(Contact.organization == organization)
    contacts = (await db.execute(query)).scalars().all()
    return [_contact_payload(contact) for contact in contacts]


@router.get("/api/vessels/{mmsi}/cargo")
async def list_vessel_cargo(mmsi: str, db: AsyncSession = Depends(get_db)):
    vessel = (await db.execute(select(Vessel).where(Vessel.mmsi == mmsi))).scalar_one_or_none()
    if vessel is None:
        raise HTTPException(status_code=404, detail="Vessel not found")
    cargo = (
        await db.execute(
            select(Cargo).options(selectinload(Cargo.evidence_images)).where(Cargo.vessel_id == vessel.id).order_by(Cargo.type)
        )
    ).scalars().all()
    return {"vessel": {"id": str(vessel.id), "mmsi": vessel.mmsi, "name": vessel.name}, "cargo": [_cargo_payload(item) for item in cargo]}


@router.post("/api/vessels/{mmsi}/cargo")
async def create_vessel_cargo(mmsi: str, request: CargoCreateRequest, db: AsyncSession = Depends(get_db)):
    vessel = (await db.execute(select(Vessel).where(Vessel.mmsi == mmsi))).scalar_one_or_none()
    if vessel is None:
        raise HTTPException(status_code=404, detail="Vessel not found")
    cargo = Cargo(vessel_id=vessel.id, **request.model_dump())
    db.add(cargo)
    await db.commit()
    await db.refresh(cargo)
    cargo.evidence_images = []
    return _cargo_payload(cargo)


@router.post("/api/cargo/{cargo_id}/evidence", status_code=201)
async def upload_cargo_evidence(cargo_id: str, image: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    cargo = await db.get(Cargo, cargo_id)
    if cargo is None:
        raise HTTPException(status_code=404, detail="Cargo item not found")
    if image.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=415, detail="Only JPEG, PNG, and WebP images are supported")
    data = await image.read(MAX_EVIDENCE_IMAGE_BYTES + 1)
    if len(data) > MAX_EVIDENCE_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Evidence images must be 8 MB or smaller")
    suffix = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}[image.content_type]
    stored_name = f"{uuid.uuid4().hex}{suffix}"
    EVIDENCE_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    (EVIDENCE_UPLOAD_DIR / stored_name).write_bytes(data)
    evidence = CargoEvidenceImage(
        cargo_id=cargo.id,
        filename=image.filename or stored_name,
        storage_path=stored_name,
        content_type=image.content_type,
        file_size=len(data),
    )
    db.add(evidence)
    await db.commit()
    await db.refresh(evidence)
    return {
        "id": str(evidence.id),
        "filename": evidence.filename,
        "content_type": evidence.content_type,
        "file_size": evidence.file_size,
        "url": f"/uploads/cargo/{evidence.storage_path}",
    }


@router.get("/api/vessels/{mmsi}/voyage-forecast")
async def get_voyage_forecast(mmsi: str, db: AsyncSession = Depends(get_db)):
    """Return live tracking, weather risk, and derived arrival/departure estimates."""
    vessel = (await db.execute(select(Vessel).where(Vessel.mmsi == mmsi))).scalar_one_or_none()
    if vessel is None:
        raise HTTPException(status_code=404, detail="Vessel not found")

    now = datetime.now(timezone.utc)
    weather_events = (
        await db.execute(
            select(WeatherEvent).where(
                WeatherEvent.start_time <= now,
                or_(WeatherEvent.end_time.is_(None), WeatherEvent.end_time >= now),
            )
        )
    ).scalars().all()
    weather_risk = score_weather_risk(weather_events, [(vessel.lat, vessel.lon)])
    eta_prediction = predict_delay(_numeric_mmsi(vessel.mmsi))
    delay_hours = round(max(0.0, float(eta_prediction.get("predicted_delay_hours", 0.0))), 2)
    speed = max(1.0, float(vessel.speed or 1.0))
    transit_hours = round(max(8.0, 420.0 / speed), 2)
    scheduled_arrival = now + timedelta(hours=transit_hours)
    estimated_arrival = scheduled_arrival + timedelta(hours=delay_hours)
    scheduled_departure = now - timedelta(hours=4)
    estimated_departure = scheduled_departure + timedelta(hours=delay_hours)

    return {
        "vessel": {
            "mmsi": vessel.mmsi,
            "name": vessel.name,
            "lat": vessel.lat,
            "lon": vessel.lon,
            "speed": vessel.speed,
            "heading": vessel.heading,
            "destination_port": vessel.destination_port,
            "last_updated": vessel.last_updated.isoformat() if vessel.last_updated else None,
        },
        "tracking_status": "live",
        "weather": {
            "risk_score": round(float(weather_risk.get("score", 0.0)), 2),
            "summary": weather_risk.get("reason", "No active weather events overlap the route."),
            "events": [
                {"type": event.type, "severity": event.severity, "radius_km": event.radius_km}
                for event in weather_events
            ],
        },
        "arrival": {
            "scheduled_at": scheduled_arrival.isoformat(),
            "estimated_at": estimated_arrival.isoformat(),
            "delay_hours": delay_hours,
        },
        "departure": {
            "scheduled_at": scheduled_departure.isoformat(),
            "estimated_at": estimated_departure.isoformat(),
            "delay_hours": delay_hours,
        },
        "estimate_note": "Arrival and departure times are operational estimates based on live speed, route distance, and the ETA model.",
    }


@router.get("/api/alerts/{alert_id}/thread")
async def get_alert_thread(alert_id: str, db: AsyncSession = Depends(get_db)):
    alert = await db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    contacts_query = select(Contact).order_by(Contact.organization, Contact.name)
    if alert.related_port_id:
        contacts_query = contacts_query.where(Contact.port_id == alert.related_port_id)
    contacts = (await db.execute(contacts_query)).scalars().all()
    if not contacts:
        contacts = (await db.execute(select(Contact).order_by(Contact.organization, Contact.name))).scalars().all()
    contact_map = {contact.id: contact for contact in contacts}
    messages = (await db.execute(select(Message).where(Message.alert_id == alert.id).order_by(Message.created_at))).scalars().all()
    return {
        "alert_id": str(alert.id),
        "severity": alert.severity,
        "high_severity": alert.severity.lower() in {"high", "critical"},
        "role_tags": sorted({contact.role for contact in contacts}) if alert.severity.lower() in {"high", "critical"} else [],
        "contacts": [_contact_payload(contact) for contact in contacts],
        "messages": [_message_payload(message, contact_map[message.contact_id]) for message in messages if message.contact_id in contact_map],
    }


@router.post("/api/alerts/{alert_id}/thread/messages")
async def post_alert_message(alert_id: str, request: ThreadMessageRequest, db: AsyncSession = Depends(get_db)):
    alert = await db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    contact = await db.get(Contact, request.contact_id)
    if contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")
    message = Message(alert_id=alert.id, contact_id=contact.id, message_text=request.message_text.strip())
    db.add(message)
    await db.commit()
    await db.refresh(message)
    return _message_payload(message, contact)


def _numeric_mmsi(mmsi: str | None) -> int:
    digits = "".join(character for character in str(mmsi or "") if character.isdigit())
    return int(digits[-9:] or "1")


async def _explanation_context(alert: Alert, vessel: Vessel | None, db: AsyncSession) -> dict:
    weather_events = (
        await db.execute(
            select(WeatherEvent).where(
                WeatherEvent.start_time <= datetime.now(timezone.utc),
                or_(WeatherEvent.end_time.is_(None), WeatherEvent.end_time >= datetime.now(timezone.utc)),
            )
        )
    ).scalars().all()
    vessel_data = None
    eta_features = {}
    weather_context = []
    if vessel:
        vessel_data = {
            "name": vessel.name,
            "mmsi": vessel.mmsi,
            "position": {"lat": vessel.lat, "lon": vessel.lon},
            "speed_knots": vessel.speed,
            "heading_degrees": vessel.heading,
            "destination_port": vessel.destination_port,
        }
        eta_prediction = predict_delay(_numeric_mmsi(vessel.mmsi))
        eta_features = {
            "predicted_delay_hours": eta_prediction["predicted_delay_hours"],
            "confidence_score": eta_prediction["confidence_score"],
            "shap_feature_importance": eta_prediction.get("feature_importance", {}),
        }
        weather_risk = score_weather_risk(
            weather_events,
            [(vessel.lat, vessel.lon)],
        )
        weather_context = [
            {
                "type": event.type,
                "severity": event.severity,
                "distance_context": f"within {event.radius_km} km of the vessel position",
                "active_from": event.start_time.isoformat(),
                "active_until": event.end_time.isoformat() if event.end_time else None,
            }
            for event in weather_events
        ]
    else:
        weather_risk = {"score": 0.0, "reason": "No related vessel is available."}
    return {
        "alert": _alert_payload(alert, vessel),
        "risk_factors": {
            "alert_description": alert.description,
            "alert_severity": alert.severity,
            "weather_risk_score": weather_risk["score"],
            "weather_risk_reason": weather_risk["reason"],
        },
        "vessel": vessel_data,
        "eta_model": eta_features,
        "weather_context": weather_context,
    }


@router.post("/api/alerts/{alert_id}/explain")
async def explain_alert(
    alert_id: str,
    request: AlertExplanationRequest,
    db: AsyncSession = Depends(get_db),
):
    if not settings.ANTHROPIC_API_KEY.strip():
        raise HTTPException(status_code=503, detail="ANTHROPIC_API_KEY is not configured on the backend.")
    try:
        alert = await db.get(Alert, alert_id)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid alert id: {exc}") from exc
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")

    vessel = await db.get(Vessel, alert.related_vessel_id) if alert.related_vessel_id else None
    context = await _explanation_context(alert, vessel, db)
    system_prompt = (
        "You are CoastFlow AI's maritime operations explanation assistant. "
        "Explain alerts in plain language for an operations team. Use only the supplied data. "
        "Clearly separate observed facts from reasonable considerations. Do not claim certainty, "
        "do not invent weather or vessel details, and do not issue commands. Give a short explanation, "
        "then 2-4 practical considerations with safety as the first priority."
    )
    conversation = [
        message for message in request.messages[-8:]
        if message.get("role") in {"user", "assistant"} and message.get("content", "").strip()
    ]
    conversation.append({
        "role": "user",
        "content": f"Alert context (JSON):\n{context}\n\nOperator question: {request.question}",
    })
    payload = {
        "model": settings.ANTHROPIC_MODEL,
        "max_tokens": 800,
        "system": system_prompt,
        "messages": conversation,
    }
    headers = {
        "x-api-key": settings.ANTHROPIC_API_KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                json=payload,
            )
        if response.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"Anthropic API error: {response.text[:500]}")
        data = response.json()
        content = data.get("content", [])
        text = "\n".join(block.get("text", "") for block in content if block.get("type") == "text").strip()
        return {
            "message": text,
            "content": content,
            "model": data.get("model", settings.ANTHROPIC_MODEL),
            "context": context,
        }
    except HTTPException:
        raise
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Could not reach Anthropic API: {exc}") from exc
