"""Rolling vessel anomaly detection and weather-aware risk scoring."""

from __future__ import annotations

import math
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Deque, Dict, Iterable, List, Sequence

import numpy as np
from sklearn.ensemble import IsolationForest


EARTH_RADIUS_KM = 6371.0
ROLLING_WINDOW_SIZE = 30
MINIMUM_MODEL_SAMPLES = 8
BERTH_COORDINATES = (
    (18.9499, 72.9512),
    (18.9388, 72.8453),
    (18.9545, 72.9480),
    (18.9320, 72.9560),
)


def _angular_delta(current: float, previous: float) -> float:
    """Return the shortest absolute difference between two headings."""
    return abs((current - previous + 180.0) % 360.0 - 180.0)


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1_rad, lat2_rad = math.radians(lat1), math.radians(lat2)
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    value = (
        math.sin(d_lat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(d_lon / 2) ** 2
    )
    return EARTH_RADIUS_KM * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))


def _distance_to_segment_km(
    point_lat: float,
    point_lon: float,
    start_lat: float,
    start_lon: float,
    end_lat: float,
    end_lon: float,
) -> float:
    """Approximate distance to a short lat/lon segment using a local projection."""
    scale = max(math.cos(math.radians(point_lat)), 0.01)
    x = (point_lon - start_lon) * scale
    y = point_lat - start_lat
    dx = (end_lon - start_lon) * scale
    dy = end_lat - start_lat
    length_squared = dx * dx + dy * dy
    if length_squared == 0:
        return _haversine_km(point_lat, point_lon, start_lat, start_lon)
    position = max(0.0, min(1.0, (x * dx + y * dy) / length_squared))
    closest_lon = start_lon + (end_lon - start_lon) * position
    closest_lat = start_lat + (end_lat - start_lat) * position
    return _haversine_km(point_lat, point_lon, closest_lat, closest_lon)


@dataclass(frozen=True)
class VesselObservation:
    timestamp: datetime
    lat: float
    lon: float
    speed: float | None
    heading: float | None
    berth_bunching: float = 0.0


class RollingAnomalyDetector:
    """Detect unusual vessel behavior from a bounded rolling feature window."""

    def __init__(self, window_size: int = ROLLING_WINDOW_SIZE) -> None:
        self.history: Dict[str, Deque[VesselObservation]] = defaultdict(
            lambda: deque(maxlen=window_size)
        )
        self.model = IsolationForest(
            n_estimators=100,
            contamination=0.12,
            random_state=42,
        )

    def observe(self, vessel: Dict[str, Any], nearby_vessels: Iterable[Dict[str, Any]]) -> dict:
        mmsi = str(vessel["mmsi"])
        observations = self.history[mmsi]
        current = VesselObservation(
            timestamp=vessel.get("last_updated") or datetime.now(timezone.utc),
            lat=float(vessel["lat"]),
            lon=float(vessel["lon"]),
            speed=float(vessel["speed"]) if vessel.get("speed") is not None else None,
            heading=float(vessel["heading"]) if vessel.get("heading") is not None else None,
        )
        previous = observations[-1] if observations else None
        observations.append(current)

        speed_drop = 0.0
        heading_change = 0.0
        if previous and current.speed is not None and previous.speed is not None:
            speed_drop = max(0.0, previous.speed - current.speed)
        if previous and current.heading is not None and previous.heading is not None:
            heading_change = _angular_delta(current.heading, previous.heading)

        nearby_count = sum(
            1
            for other in nearby_vessels
            if str(other.get("mmsi")) != mmsi
            and _haversine_km(
                current.lat,
                current.lon,
                float(other["lat"]),
                float(other["lon"]),
            ) <= 0.75
        )
        near_berth = any(
            _haversine_km(current.lat, current.lon, berth_lat, berth_lon) <= 1.0
            for berth_lat, berth_lon in BERTH_COORDINATES
        )
        berth_bunching = float(nearby_count if near_berth else 0)
        observations[-1] = VesselObservation(
            timestamp=current.timestamp,
            lat=current.lat,
            lon=current.lon,
            speed=current.speed,
            heading=current.heading,
            berth_bunching=berth_bunching,
        )

        feature = np.array([
            current.speed or 0.0,
            speed_drop,
            heading_change,
            berth_bunching,
        ], dtype=float)
        feature_window = self._features_for(observations)

        model_flag = False
        model_score = 0.0
        if len(feature_window) >= MINIMUM_MODEL_SAMPLES:
            self.model.fit(feature_window)
            model_flag = bool(self.model.predict([feature])[0] == -1)
            decision = float(self.model.decision_function([feature])[0])
            model_score = max(0.0, min(100.0, 50.0 - decision * 100.0))

        behavior_flags: List[str] = []
        if speed_drop >= 4.0:
            behavior_flags.append(f"speed dropped by {speed_drop:.1f} knots")
        if heading_change >= 45.0:
            behavior_flags.append(f"heading changed by {heading_change:.0f} degrees")
        if nearby_count >= 3:
            behavior_flags.append(f"{nearby_count} vessels are within 750 m")

        rule_score = min(
            100.0,
            max(
                speed_drop / 8.0 * 100.0,
                heading_change / 120.0 * 100.0,
                nearby_count / 5.0 * 100.0,
            ),
        )
        score = round(max(model_score if model_flag else 0.0, rule_score), 2)
        return {
            "mmsi": mmsi,
            "score": score,
            "model_flag": model_flag,
            "behavior_flags": behavior_flags,
            "route_points": [(item.lat, item.lon) for item in observations],
        }

    @staticmethod
    def _features_for(observations: Sequence[VesselObservation]) -> np.ndarray:
        rows: List[List[float]] = []
        previous: VesselObservation | None = None
        for item in observations:
            speed_drop = 0.0
            heading_change = 0.0
            if previous and item.speed is not None and previous.speed is not None:
                speed_drop = max(0.0, previous.speed - item.speed)
            if previous and item.heading is not None and previous.heading is not None:
                heading_change = _angular_delta(item.heading, previous.heading)
            rows.append([item.speed or 0.0, speed_drop, heading_change, item.berth_bunching])
            previous = item
        return np.asarray(rows, dtype=float)


SEVERITY_WEIGHTS = {
    "low": 15.0,
    "moderate": 35.0,
    "medium": 50.0,
    "high": 75.0,
    "severe": 90.0,
    "critical": 100.0,
}


def score_weather_risk(
    weather_events: Iterable[Any],
    route_points: Sequence[tuple[float, float]],
    now: datetime | None = None,
) -> dict:
    """Score active weather events whose radius intersects the recent route."""
    current_time = now or datetime.now(timezone.utc)
    active_events = []
    for event in weather_events:
        start_time = event.start_time
        end_time = event.end_time
        if start_time.tzinfo is None:
            start_time = start_time.replace(tzinfo=timezone.utc)
        if end_time is not None and end_time.tzinfo is None:
            end_time = end_time.replace(tzinfo=timezone.utc)
        if start_time > current_time or (end_time is not None and end_time < current_time):
            continue
        if not _route_overlaps_event(route_points, event.lat, event.lon, event.radius_km):
            continue
        active_events.append(event)

    if not active_events:
        return {"score": 0.0, "reason": "No active weather events overlap the recent route."}

    contributions = []
    for event in active_events:
        severity_score = SEVERITY_WEIGHTS.get(str(event.severity).lower(), 40.0)
        contributions.append(severity_score)
    score = round(min(100.0, max(contributions) + min(20.0, (len(contributions) - 1) * 5.0)), 2)
    names = ", ".join(f"{event.severity} {event.type}" for event in active_events[:3])
    reason = f"Route overlaps {names}; weather conditions may affect vessel handling."
    return {"score": score, "reason": reason, "event_ids": [str(event.id) for event in active_events]}


def _route_overlaps_event(
    route_points: Sequence[tuple[float, float]],
    event_lat: float,
    event_lon: float,
    radius_km: float,
) -> bool:
    if not route_points:
        return False
    if len(route_points) == 1:
        return _haversine_km(route_points[0][0], route_points[0][1], event_lat, event_lon) <= radius_km
    return any(
        _distance_to_segment_km(event_lat, event_lon, start[0], start[1], end[0], end[1]) <= radius_km
        for start, end in zip(route_points, route_points[1:])
    )


def risk_reason(anomaly: dict, weather: dict) -> str:
    reasons = list(anomaly.get("behavior_flags", []))
    if not reasons and anomaly.get("model_flag"):
        reasons.append("the vessel's recent behavior differs from its normal pattern")
    if weather.get("score", 0) > 0:
        reasons.append(weather["reason"])
    return "; ".join(reasons) or weather.get("reason", "No unusual behavior detected.")


def risk_severity(score: float) -> str:
    if score >= 85:
        return "critical"
    if score >= 65:
        return "high"
    if score >= 40:
        return "medium"
    return "low"


def alert_cooldown_cutoff(minutes: int = 15) -> datetime:
    return datetime.now(timezone.utc) - timedelta(minutes=minutes)
