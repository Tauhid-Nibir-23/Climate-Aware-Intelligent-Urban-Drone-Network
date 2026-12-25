"""
Dispatching and Scheduling Algorithms for Multi-Drone Delivery.
Compares Baseline FCFS with Proposed Battery-Aware Assignment.
"""
from __future__ import annotations
import math
from typing import List, Optional, Tuple
from src.models import Drone, DeliveryRequest, DroneStatus
from src.network import DumkiNetwork
from src.config import WeatherScenario
from src.physics import round_trip_energy_wh

class BaseDispatcher:
    """Abstract base class for drone dispatch policies."""
    def __init__(self, name: str):
        self.name = name

    def select_drone_for_request(
        self,
        request: DeliveryRequest,
        fleet: List[Drone],
        network: DumkiNetwork,
        weather: WeatherScenario
    ) -> Optional[Drone]:
        raise NotImplementedError

class FCFSDispatcher(BaseDispatcher):
    """
    Baseline First-Come First-Served + first idle drone in fleet order.
    All idle drones wait at the single depot, so no distance ranking takes place.
    Does NOT calculate round-trip energy feasibility before dispatch.
    """
    def __init__(self):
        super().__init__("Baseline (FCFS + Greedy)")

    def select_drone_for_request(
        self,
        request: DeliveryRequest,
        fleet: List[Drone],
        network: DumkiNetwork,
        weather: WeatherScenario
    ) -> Optional[Drone]:
        depot_id = network.get_depot_id()
        # Find idle drones currently at depot that satisfy payload and positive battery operational constraints
        available_drones = [
            d for d in fleet
            if d.is_available()
            and d.current_node == depot_id
            and d.battery.current_soc > 0.0
            and 0.0 <= request.package_weight_kg <= d.specs.max_payload_kg
        ]
        if not available_drones:
            return None
        # Never launch along a track the wind makes impossible to fly (cannot occur in legacy mode)
        if not math.isfinite(round_trip_energy_wh(
            network, weather, available_drones[0].specs, request.destination_node, request.package_weight_kg
        )):
            return None
        # Naively pick the first idle drone
        return available_drones[0]

class BatteryAwareDispatcher(BaseDispatcher):
    """
    Proposed Battery-Aware & Payload-Constrained Dispatcher (BAPA).
    Computes required round-trip energy (outbound with package, inbound empty)
    under the ambient weather scenario, enforcing the safety reserve constraint.
    """
    def __init__(self):
        super().__init__("Proposed (Battery-Aware)")

    def select_drone_for_request(
        self,
        request: DeliveryRequest,
        fleet: List[Drone],
        network: DumkiNetwork,
        weather: WeatherScenario
    ) -> Optional[Drone]:
        depot_id = network.get_depot_id()
        available_drones = [
            d for d in fleet
            if d.is_available()
            and d.current_node == depot_id
            and 0.0 <= request.package_weight_kg <= d.specs.max_payload_kg
        ]
        if not available_drones:
            return None

        feasible_candidates: List[Tuple[Drone, float]] = []

        for drone in available_drones:
            # Loaded outbound leg plus empty return leg under the ambient weather
            total_trip_wh = round_trip_energy_wh(
                network, weather, drone.specs, request.destination_node, request.package_weight_kg
            )
            required_soc_fraction = total_trip_wh / drone.specs.battery_capacity_wh
            projected_final_soc = drone.battery.current_soc - required_soc_fraction

            # Check hard safety reserve constraint
            if projected_final_soc >= drone.specs.min_reserve_soc:
                feasible_candidates.append((drone, projected_final_soc))

        if not feasible_candidates:
            # No drone can safely perform this trip right now; keep order safely in queue
            return None

        # Best-fit selection: pick the drone that leaves the lowest acceptable surplus above reserve,
        # preserving the highest-capacity drones for longer/heavier upcoming missions.
        feasible_candidates.sort(key=lambda x: x[1])
        return feasible_candidates[0][0]

