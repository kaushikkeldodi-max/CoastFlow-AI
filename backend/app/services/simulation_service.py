"""In-memory what-if simulation engine for coastal operations."""

from __future__ import annotations

import math
from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping

from app.models.eta_predictor import predict_delay
from app.services.risk_service import score_weather_risk


SCENARIO_TYPES = {
    "cyclone",
    "port_closure",
    "crane_failure",
    "vessel_bunching",
    "demand_spike",
}


@dataclass
class SimulationState:
    vessels: List[dict]
    ports: List[dict]
    warehouses: List[dict]


def _safe_number(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _vessel_id(mmsi: str) -> int:
    digits = "".join(character for character in str(mmsi) if character.isdigit())
    return int(digits[-9:] or "1")


def _port_matches(port: Mapping[str, Any], parameters: Mapping[str, Any]) -> bool:
    target = parameters.get("port_id") or parameters.get("port_name")
    if target is None:
        return False
    target_text = str(target).lower()
    name = str(port.get("name", "")).lower()
    aliases = {
        "jnpt": "jawaharlal nehru",
        "mbpa": "mumbai port",
        "nsict": "nsict",
        "bmct": "bmct",
    }
    alias = aliases.get(target_text)
    return (
        str(port.get("id")) == str(target)
        or name == target_text
        or target_text in name
        or (alias is not None and alias in name)
    )


def _warehouse_matches(warehouse: Mapping[str, Any], parameters: Mapping[str, Any]) -> bool:
    target = parameters.get("warehouse_id") or parameters.get("warehouse_name")
    if target is None:
        return False
    return str(warehouse.get("id")) == str(target) or str(warehouse.get("name", "")).lower() == str(target).lower()


def _nearest_port(vessel: Mapping[str, Any], ports: Iterable[Mapping[str, Any]]) -> dict | None:
    candidates = list(ports)
    if not candidates:
        return None
    return min(
        candidates,
        key=lambda port: (
            (_safe_number(vessel.get("lat")) - _safe_number(port.get("lat"))) ** 2
            + (_safe_number(vessel.get("lon")) - _safe_number(port.get("lon"))) ** 2
        ),
    )


def _build_state(vessels: Iterable[Any], ports: Iterable[Any], warehouses: Iterable[Any]) -> SimulationState:
    return SimulationState(
        vessels=[
            {
                "id": str(vessel.id),
                "mmsi": vessel.mmsi,
                "name": vessel.name,
                "lat": vessel.lat,
                "lon": vessel.lon,
                "speed": vessel.speed,
                "heading": vessel.heading,
                "destination_port": vessel.destination_port,
            }
            for vessel in vessels
        ],
        ports=[
            {
                "id": str(port.id),
                "name": port.name,
                "lat": port.lat,
                "lon": port.lon,
                "total_berths": port.total_berths,
                "available_berths": port.available_berths,
            }
            for port in ports
        ],
        warehouses=[
            {
                "id": str(warehouse.id),
                "name": warehouse.name,
                "lat": warehouse.lat,
                "lon": warehouse.lon,
                "capacity": warehouse.capacity,
                "current_utilization": warehouse.current_utilization,
            }
            for warehouse in warehouses
        ],
    )


def _metrics(state: SimulationState, weather_events: Iterable[Any], extra_delay: float = 0.0) -> dict:
    delays = []
    weather_risks = []
    for vessel in state.vessels:
        prediction = predict_delay(_vessel_id(vessel["mmsi"]))
        delays.append(max(0.0, prediction["predicted_delay_hours"] + extra_delay))
        weather = score_weather_risk(
            weather_events,
            [(_safe_number(vessel.get("lat")), _safe_number(vessel.get("lon")))],
        )
        weather_risks.append(weather["score"])

    total_berths = sum(max(0, int(port["total_berths"])) for port in state.ports)
    available_berths = sum(max(0, int(port["available_berths"])) for port in state.ports)
    berth_utilization = 0.0
    if total_berths:
        berth_utilization = (1 - available_berths / total_berths) * 100

    overflow_risks = []
    for warehouse in state.warehouses:
        capacity = max(_safe_number(warehouse.get("capacity")), 1.0)
        overflow_risks.append(max(0.0, (_safe_number(warehouse.get("current_utilization")) / capacity - 1) * 100))

    return {
        "average_delay_hours": round(sum(delays) / len(delays), 2) if delays else 0.0,
        "berth_utilization_pct": round(berth_utilization, 2),
        "warehouse_overflow_risk_pct": round(max(overflow_risks, default=0.0), 2),
        "average_risk_score": round(sum(weather_risks) / len(weather_risks), 2) if weather_risks else 0.0,
        "vessels_analyzed": len(state.vessels),
    }


def _apply_disruption(state: SimulationState, scenario_type: str, parameters: Mapping[str, Any]) -> tuple[float, List[str]]:
    notes: List[str] = []
    extra_delay = 0.0

    if scenario_type == "cyclone":
        speed_factor = max(0.2, min(1.0, _safe_number(parameters.get("speed_factor"), 0.55)))
        for vessel in state.vessels:
            if vessel["speed"] is not None:
                vessel["speed"] = round(_safe_number(vessel["speed"]) * speed_factor, 2)
        for port in state.ports:
            port["available_berths"] = max(0, int(port["available_berths"] * 0.5))
        extra_delay = _safe_number(parameters.get("delay_hours"), 12.0)
        notes.append(f"Vessel speeds reduced to {speed_factor:.0%} and berth availability halved.")

    elif scenario_type == "port_closure":
        closed = [port for port in state.ports if _port_matches(port, parameters)]
        if not closed and state.ports:
            closed = [state.ports[0]]
        for port in closed:
            port["available_berths"] = 0
            for vessel in state.vessels:
                if str(vessel.get("destination_port", "")).lower() == str(port["name"]).lower():
                    alternate = next((candidate for candidate in state.ports if candidate not in closed), None)
                    if alternate:
                        vessel["destination_port"] = alternate["name"]
        extra_delay = _safe_number(parameters.get("delay_hours"), 18.0)
        notes.append(f"{len(closed)} port closure applied and affected vessels rerouted.")

    elif scenario_type == "crane_failure":
        affected = [port for port in state.ports if _port_matches(port, parameters)]
        if not affected and state.ports:
            affected = [state.ports[0]]
        reduction = max(1, int(_safe_number(parameters.get("berths_affected"), 1)))
        for port in affected:
            port["available_berths"] = max(0, int(port["available_berths"]) - reduction)
        extra_delay = _safe_number(parameters.get("delay_hours"), 8.0)
        notes.append(f"{reduction} berth capacity unit(s) removed at {len(affected)} port(s).")

    elif scenario_type == "vessel_bunching":
        target_port = next((port for port in state.ports if _port_matches(port, parameters)), None)
        target_port = target_port or _nearest_port(state.vessels[0], state.ports) if state.vessels else target_port
        affected_count = max(2, int(_safe_number(parameters.get("vessels_affected"), 3)))
        if target_port:
            for vessel in state.vessels[:affected_count]:
                vessel["destination_port"] = target_port["name"]
            target_port["available_berths"] = max(0, int(target_port["available_berths"]) - affected_count)
        extra_delay = _safe_number(parameters.get("delay_hours"), 6.0)
        notes.append(f"{min(affected_count, len(state.vessels))} vessels concentrated at one berth area.")

    elif scenario_type == "demand_spike":
        target_warehouses = [warehouse for warehouse in state.warehouses if _warehouse_matches(warehouse, parameters)]
        if not target_warehouses and parameters.get("warehouse_id") is not None:
            try:
                index = int(parameters["warehouse_id"]) - 1
                target_warehouses = [state.warehouses[index]] if 0 <= index < len(state.warehouses) else []
            except (TypeError, ValueError):
                target_warehouses = []
        target_warehouses = target_warehouses or state.warehouses
        increase_pct = max(0.0, _safe_number(parameters.get("increase_pct"), 25.0))
        for warehouse in target_warehouses:
            warehouse["current_utilization"] = round(
                _safe_number(warehouse["current_utilization"]) * (1 + increase_pct / 100), 2
            )
        extra_delay = _safe_number(parameters.get("delay_hours"), 2.0)
        notes.append(f"Warehouse demand increased by {increase_pct:.0f}%.")

    return extra_delay, notes


def _recommendations(scenario_type: str, before: dict, after: dict, parameters: Mapping[str, Any]) -> List[dict]:
    delta_delay = after["average_delay_hours"] - before["average_delay_hours"]
    delta_berth = after["berth_utilization_pct"] - before["berth_utilization_pct"]
    delta_overflow = after["warehouse_overflow_risk_pct"] - before["warehouse_overflow_risk_pct"]

    templates = {
        "cyclone": [
            ("Suspend departures and stage vessels outside the storm corridor", "2-4 h", "low", 0.8),
            ("Prioritize sheltered berths for the highest-risk vessels", "1-2 h", "medium", 0.7),
            ("Reroute arrivals to the nearest open port", "3-6 h", "medium", 0.6),
        ],
        "port_closure": [
            ("Reroute affected vessels to the next available port", "3-6 h", "medium", 0.9),
            ("Prioritize critical cargo at alternate berths", "1-3 h", "low", 0.8),
            ("Hold low-priority departures until the port reopens", "6-12 h", "low", 0.6),
        ],
        "crane_failure": [
            ("Prioritize berth capacity for time-sensitive vessels", "1-2 h", "medium", 0.9),
            ("Shift cargo handling to the nearest available terminal", "3-5 h", "medium", 0.8),
            ("Schedule repair crew and defer low-priority moves", "4-8 h", "low", 0.6),
        ],
        "vessel_bunching": [
            ("Sequence arrivals by ETA and assign staggered berth windows", "1-3 h", "low", 0.9),
            ("Reroute the slowest vessel to an alternate port", "2-4 h", "medium", 0.8),
            ("Create a controlled holding area outside the berth approach", "2-5 h", "medium", 0.6),
        ],
        "demand_spike": [
            ("Divert incoming cargo to warehouses with spare capacity", "2-4 h", "low", 0.9),
            ("Prioritize high-value and perishable cargo", "1-2 h", "low", 0.8),
            ("Add temporary storage capacity at the nearest hub", "1-2 days", "medium", 0.6),
        ],
    }
    ranked = []
    for rank, (title, time, safety, effectiveness) in enumerate(templates[scenario_type], start=1):
        benefit = max(0.0, delta_delay) * effectiveness + max(0.0, delta_overflow) * 0.5
        ranked.append({
            "rank": rank,
            "title": title,
            "estimated_time": time,
            "estimated_cost": "low" if rank == 1 else "medium",
            "safety_tradeoff": safety,
            "estimated_benefit": round(benefit, 2),
            "tradeoff": f"Reduces approximately {benefit:.1f} risk-adjusted delay points; berth utilization changes by {delta_berth:+.1f} percentage points.",
        })
    return ranked


def run_simulation(
    scenario_type: str,
    parameters: Mapping[str, Any],
    vessels: Iterable[Any],
    ports: Iterable[Any],
    warehouses: Iterable[Any],
    weather_events: Iterable[Any],
) -> dict:
    if scenario_type not in SCENARIO_TYPES:
        raise ValueError(f"Unsupported scenario type: {scenario_type}")
    baseline_state = _build_state(vessels, ports, warehouses)
    modified_state = deepcopy(baseline_state)
    before = _metrics(baseline_state, weather_events)
    extra_delay, notes = _apply_disruption(modified_state, scenario_type, parameters)
    after = _metrics(modified_state, weather_events, extra_delay=extra_delay)
    return {
        "scenario_type": scenario_type,
        "parameters": dict(parameters),
        "summary": notes,
        "before": before,
        "after": after,
        "delta": {
            key: round(after[key] - before[key], 2)
            for key in before
            if isinstance(before[key], (int, float))
        },
        "recommendations": _recommendations(scenario_type, before, after, parameters),
    }
