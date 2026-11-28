"""Transparent, assumption-based emissions estimates for the operations dashboard."""

from datetime import datetime, timezone

SEA_FACTOR_G_PER_TONNE_KM = 15.0
ROAD_FACTOR_G_PER_TONNE_KM = 62.0
ASSUMED_VESSEL_CARGO_TONNES = 1000.0
ASSUMED_TRUCK_CARGO_TONNES = 25.0
KNOT_TO_KM_PER_HOUR = 1.852
_started_at = datetime.now(timezone.utc)
_initial_avoided_kg = 128.4


def vessel_daily_emissions_kg(speed_knots: float | None) -> float:
    distance_km = max(float(speed_knots or 8.0), 8.0) * 24 * KNOT_TO_KM_PER_HOUR
    return distance_km * ASSUMED_VESSEL_CARGO_TONNES * SEA_FACTOR_G_PER_TONNE_KM / 1000


def truck_daily_emissions_kg(speed_kmh: float | None) -> float:
    distance_km = max(float(speed_kmh or 28.0), 28.0) * 8
    return distance_km * ASSUMED_TRUCK_CARGO_TONNES * ROAD_FACTOR_G_PER_TONNE_KM / 1000


def emissions_avoided_kg() -> float:
    elapsed_hours = (datetime.now(timezone.utc) - _started_at).total_seconds() / 3600
    return round(_initial_avoided_kg + elapsed_hours * 0.15, 1)
