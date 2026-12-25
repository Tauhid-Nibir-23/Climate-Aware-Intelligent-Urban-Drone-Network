"""
Single source of truth for flight-leg time and energy.

Two wind models:
- "legacy": the original model. Wind only scales power (+3% per m/s) and never changes
  ground speed. Kept as default so archived results stay reproducible.
- "ground_speed": wind changes ground speed through the wind triangle, hence flight time and
  energy. The +3% per m/s term is dropped to avoid counting wind twice.

Assumptions of "ground_speed": constant airspeed, uniform steady wind, no gusts, level flight,
power at a given payload independent of heading. Not calibrated with flight data.
"""
from __future__ import annotations
import math
from typing import Tuple

from src.config import DroneSpecs, WeatherScenario
from src.network import DumkiNetwork

MIN_GROUND_SPEED_MPS = 1.0


def bearing_deg(network: DumkiNetwork, origin: str, dest: str) -> float:
    """Initial great-circle track from origin to dest (degrees clockwise from north)."""
    lat1, lon1 = map(math.radians, network.get_coordinates(origin))
    lat2, lon2 = map(math.radians, network.get_coordinates(dest))
    y = math.sin(lon2 - lon1) * math.cos(lat2)
    x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(lon2 - lon1)
    return math.degrees(math.atan2(y, x)) % 360.0


def ground_speed_mps(airspeed: float, wind_speed: float, wind_from_deg: float, track_deg: float) -> float:
    """Ground speed along the track; 0.0 if the track cannot be held against the wind."""
    rel = math.radians(wind_from_deg - track_deg)
    head, cross = wind_speed * math.cos(rel), wind_speed * math.sin(rel)
    if abs(cross) >= airspeed:
        return 0.0
    speed = math.sqrt(airspeed ** 2 - cross ** 2) - head
    return speed if speed >= MIN_GROUND_SPEED_MPS else 0.0


def leg_time_and_energy(
    network: DumkiNetwork, weather: WeatherScenario, specs: DroneSpecs,
    origin: str, dest: str, payload_kg: float,
) -> Tuple[float, float]:
    """Returns (minutes, watt-hours) for one leg; (inf, inf) if the leg cannot be flown."""
    distance_m = network.get_distance_km(origin, dest) * 1000.0
    if weather.wind_model == "legacy" or distance_m == 0.0:
        speed = specs.cruising_speed_mps
    elif weather.wind_model == "ground_speed":
        speed = ground_speed_mps(specs.cruising_speed_mps, weather.headwind_mps,
                                 weather.wind_from_deg, bearing_deg(network, origin, dest))
        if speed <= 0.0:
            return math.inf, math.inf
    else:
        raise ValueError(f"Unknown wind_model '{weather.wind_model}'")
    time_s = distance_m / speed + specs.takeoff_landing_time_s
    power_w = specs.base_power_w + specs.payload_power_coeff_w_per_kg * payload_kg
    return time_s / 60.0, power_w * (time_s / 3600.0) * weather.climate_multiplier


def round_trip_energy_wh(network, weather, specs, dest: str, payload_kg: float) -> float:
    """Loaded outbound plus empty return, from the depot."""
    depot = network.get_depot_id()
    return (leg_time_and_energy(network, weather, specs, depot, dest, payload_kg)[1]
            + leg_time_and_energy(network, weather, specs, dest, depot, 0.0)[1])
