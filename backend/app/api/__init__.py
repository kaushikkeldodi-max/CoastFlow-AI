"""API Router package for CoastFlow AI.

Provides ETA prediction, demand forecasting, and scenario simulation endpoints.
"""

from datetime import datetime, timezone
from typing import Any, Dict, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import desc, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.eta_predictor import predict_delay
from ..models.demand_forecast import get_forecast_json
from ..db.database import get_db
from ..config import settings
from ..db.models import Alert, Contact, Message, Port, Vessel, Warehouse, WeatherEvent
from ..models.eta_predictor import predict_delay
from ..services.risk_service import score_weather_risk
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

@router.post("/api/predict/eta")
async def predict_eta(request: EtaRequest):
    try:
        result = predict_delay(request.vessel_id)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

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
