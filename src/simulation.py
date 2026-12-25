"""
Core Discrete-Event Simulation (DES) Engine using SimPy.
Simulates fleet flight dynamics, battery drain, payload drop-offs, and charging bay queues.

Lifecycle & Metric Definitions:
1. Delivery Success:
   Customer package is physically transported from the depot and delivered at `destination_node`
   (`request.status == "DELIVERED"`, recorded in `completed_orders`).
2. Mission Success:
   Full round-trip completion where the drone delivers the package at `destination_node` AND
   returns safely to the depot with remaining battery (`request.mission_status == "COMPLETED"`,
   recorded in `completed_missions`).
3. Drone Failure:
   Mid-air battery exhaustion (`SoC == 0.0`) on either the outbound leg (`OUTBOUND_FAILED`)
   or the return leg (`RETURN_FAILED`), transitioning the drone to `DroneStatus.FAILED_OUT_OF_BATTERY`
   and recording the mission in `failed_missions` (and `return_failures` if on the inbound leg).
4. Failed Delivery:
   A delivery request that fails to reach the customer at `destination_node` due to outbound
   mid-flight failure (`request.status == "FAILED"`, recorded in `failed_orders`). Mutually
   exclusive with `completed_orders` so no delivery request is ever counted twice.
"""
from __future__ import annotations
import math
import random
from typing import List, Dict, Any, Optional
import pandas as pd
import simpy

from src.models import Drone, DeliveryRequest, DroneStatus
from src.network import DumkiNetwork
from src.config import WeatherScenario
from src.algorithms import BaseDispatcher, BatteryAwareDispatcher
from src.physics import leg_time_and_energy

class DroneDeliverySimulation:
    def __init__(
        self,
        network: DumkiNetwork,
        drones: List[Drone],
        requests: List[DeliveryRequest],
        dispatcher: BaseDispatcher,
        weather: WeatherScenario,
        num_charging_bays: int = 2,
        recharge_threshold_soc: float = 0.50,
        prioritize_by_category: bool = False,
        inventory_manager: Optional[Any] = None,
        recharge_when_infeasible: bool = False,
        energy_error_sd: float = 0.0,
        energy_error_seed: int = 0
    ):
        self.network = network
        self.drones = drones
        self.requests = requests
        self.dispatcher = dispatcher
        self.weather = weather
        self.num_charging_bays = num_charging_bays
        self.recharge_threshold_soc = recharge_threshold_soc
        self.prioritize_by_category = prioritize_by_category
        self.inventory_manager = inventory_manager
        # Fixes idle-drone starvation: see _recharge_starved_drones(). Off by default so that
        # archived results stay reproducible.
        self.recharge_when_infeasible = recharge_when_infeasible
        # Relative error between predicted and actual leg energy. The dispatcher never sees it.
        self.energy_error_sd = energy_error_sd
        self.energy_error_seed = energy_error_seed
        self._inbound_restocks: Dict[str, int] = {}

        self.env = simpy.Environment()
        self.charging_station = simpy.Resource(self.env, capacity=self.num_charging_bays)
        self.events_log: List[Dict[str, Any]] = []

        # Customer delivery order queues (mutually exclusive terminal states)
        self.pending_orders: List[DeliveryRequest] = []
        self.completed_orders: List[DeliveryRequest] = []
        self.failed_orders: List[DeliveryRequest] = []

        # Full round-trip mission & return-leg tracking
        self.completed_missions: List[DeliveryRequest] = []
        self.failed_missions: List[DeliveryRequest] = []
        self.return_failures: List[DeliveryRequest] = []

    def log_event(self, event_type: str, drone_id: str, details: str, soc: float = 1.0):
        self.events_log.append({
            "simulation_time_min": round(self.env.now, 2),
            "event_type": event_type,
            "drone_id": drone_id,
            "soc": round(soc, 3),
            "details": details
        })

    def _leg(self, drone: Drone, origin: str, dest: str, payload_kg: float):
        """(minutes, Wh) for one flight leg under the current weather."""
        return leg_time_and_energy(self.network, self.weather, drone.specs, origin, dest, payload_kg)

    def _actual_wh(self, predicted_wh: float, mission_key: str) -> float:
        """Energy really drawn. Error depends on seed and mission only, so policies stay paired."""
        if self.energy_error_sd <= 0.0:
            return predicted_wh
        rng = random.Random(f"{self.energy_error_seed}-{mission_key}")
        return predicted_wh * max(0.5, 1.0 + rng.gauss(0.0, self.energy_error_sd))

    def run(self, max_duration_min: float = 360.0) -> pd.DataFrame:
        """Starts all SimPy processes and runs the event calendar."""
        self.env.process(self._order_arrival_process())
        self.env.process(self._dispatch_scheduler_process())
        self.env.run(until=max_duration_min)
        return self.get_event_log_df()

    def _order_arrival_process(self):
        """Generates order arrivals over simulation time."""
        for req in sorted(self.requests, key=lambda r: r.arrival_time_min):
            wait_time = req.arrival_time_min - self.env.now
            if wait_time > 0:
                yield self.env.timeout(wait_time)
            self.pending_orders.append(req)
            self.log_event("ORDER_ARRIVED", "SYSTEM", f"Order {req.request_id} arrived for {req.destination_node} ({req.package_weight_kg}kg)")

    def _dispatch_scheduler_process(self):
        """Continuously inspects pending orders and attempts to dispatch idle drones."""
        while True:
            energy_blocked = False
            if self.pending_orders:
                candidate_orders = (
                    sorted(self.pending_orders, key=lambda r: (r.priority_rank, r.arrival_time_min))
                    if self.prioritize_by_category
                    else list(self.pending_orders)
                )
                for req in candidate_orders:
                    if self.inventory_manager is not None and not self.inventory_manager.can_fulfill_from_hub(req.category):
                        energy_blocked |= self._try_dispatch_lateral_transshipment(req.category)
                        continue
                    selected_drone = self.dispatcher.select_drone_for_request(
                        req, self.drones, self.network, self.weather
                    )
                    if selected_drone:
                        if self.inventory_manager is not None:
                            self.inventory_manager.consume_hub_stock(req.category)
                        self.pending_orders.remove(req)
                        # Immediately lock drone state before spawning SimPy process
                        # so no concurrent request in the same tick can select this drone.
                        selected_drone.status = DroneStatus.OUTBOUND_DELIVERY
                        selected_drone.current_request_id = req.request_id
                        req.assigned_drone_id = selected_drone.drone_id
                        req.status = "IN_TRANSIT"
                        req.mission_status = "OUTBOUND"
                        req.dispatch_time_min = round(self.env.now, 2)
                        self.env.process(self._drone_mission_process(selected_drone, req))
                    else:
                        energy_blocked |= self._feasible_when_full(req)
                self._recharge_starved_drones(energy_blocked)
            yield self.env.timeout(1.0)  # Check dispatch queue every simulated minute

    def _try_dispatch_lateral_transshipment(self, category: str) -> bool:
        """Dispatches a dedicated lateral fetch from the nearest donor node when hub stock is empty.
        Returns True if a donor exists but only a better charged drone could take the trip."""
        if (
            self.inventory_manager is None
            or not self.inventory_manager.enable_transshipment
            or self._inbound_restocks.get(category, 0) > 0
        ):
            return False

        depot_id = self.network.get_depot_id()
        donor_id = self.inventory_manager.find_nearest_donor(category, depot_id, self.network)
        if donor_id is None:
            return False

        probe_req = DeliveryRequest(
            request_id=f"TRANS-{category.upper()}",
            destination_node=donor_id,
            arrival_time_min=self.env.now,
            package_weight_kg=self.inventory_manager.unit_weight_kg,
            category=category,
        )
        selected_drone = self.dispatcher.select_drone_for_request(
            probe_req, self.drones, self.network, self.weather
        )
        if selected_drone is None:
            return self._feasible_when_full(probe_req)
        if not self.inventory_manager.reserve_donor_stock(donor_id, category):
            return False

        self.inventory_manager.lateral_transshipments += 1
        self._inbound_restocks[category] = self._inbound_restocks.get(category, 0) + 1
        selected_drone.status = DroneStatus.OUTBOUND_DELIVERY
        selected_drone.current_request_id = f"RESTOCK-{category.upper()}"
        self.env.process(self._lateral_transshipment_process(selected_drone, donor_id, category))
        return False

    def _lateral_transshipment_process(self, drone: Drone, donor_id: str, category: str):
        """Flies depot -> donor (empty) -> depot (loaded) to replenish hub stock."""
        depot_id = self.network.get_depot_id()
        dist_km = self.network.get_distance_km(depot_id, donor_id)
        restock_released = False

        try:
            # Outbound empty to donor node
            drone.status = DroneStatus.OUTBOUND_DELIVERY
            out_time_min, outbound_wh = self._leg(drone, depot_id, donor_id, 0.0)
            self.log_event("LATERAL_DISPATCH", drone.drone_id, f"Fetching {category} from {donor_id}", drone.battery.current_soc)
            yield self.env.timeout(out_time_min)

            drone.total_energy_drawn_wh += min(outbound_wh, drone.battery.remaining_energy_wh)
            survived = drone.battery.discharge(outbound_wh)
            drone.total_energy_consumed_wh += outbound_wh
            drone.total_distance_km += dist_km
            drone.total_flight_time_min += out_time_min
            if not survived:
                drone.status = DroneStatus.FAILED_OUT_OF_BATTERY
                drone.failure_time_min = round(self.env.now, 2)
                drone.failed_missions += 1
                self.log_event("MISSION_FAILED", drone.drone_id, f"Battery depleted flying to donor {donor_id}!", 0.0)
                return

            drone.current_node = donor_id
            drone.status = DroneStatus.RETURNING
            self.log_event("LATERAL_PICKUP", drone.drone_id, f"Picked up 1 {category} unit at {donor_id}", drone.battery.current_soc)

            # Return loaded to depot
            ret_time_min, return_wh = self._leg(drone, donor_id, depot_id, self.inventory_manager.unit_weight_kg)
            yield self.env.timeout(ret_time_min)

            drone.total_energy_drawn_wh += min(return_wh, drone.battery.remaining_energy_wh)
            survived = drone.battery.discharge(return_wh)
            drone.total_energy_consumed_wh += return_wh
            drone.total_distance_km += dist_km
            drone.total_flight_time_min += ret_time_min
            if not survived:
                drone.status = DroneStatus.FAILED_OUT_OF_BATTERY
                drone.failure_time_min = round(self.env.now, 2)
                drone.failed_missions += 1
                self.log_event("RETURN_FAILED", drone.drone_id, f"Battery died returning with {category} from {donor_id}!", 0.0)
                return

            drone.current_node = depot_id
            self.inventory_manager.restock_hub(category, 1)
            self._inbound_restocks[category] = max(0, self._inbound_restocks.get(category, 1) - 1)
            restock_released = True
            self.log_event("HUB_RESTOCKED", drone.drone_id, f"Replenished hub {category} stock via {donor_id}", drone.battery.current_soc)

            yield from self._charge_if_needed(drone)
        finally:
            if not restock_released:
                self._inbound_restocks[category] = max(0, self._inbound_restocks.get(category, 1) - 1)

    def _drone_mission_process(self, drone: Drone, request: DeliveryRequest):
        """Models the complete delivery mission: Outbound -> Drop-off -> Inbound -> Recharging."""
        depot_id = self.network.get_depot_id()
        dest_id = request.destination_node
        dist_km = self.network.get_distance_km(depot_id, dest_id)

        # --- OUTBOUND LEG ---
        drone.status = DroneStatus.OUTBOUND_DELIVERY
        drone.current_request_id = request.request_id
        request.mission_status = "OUTBOUND"
        out_time_min, outbound_wh = self._leg(drone, depot_id, dest_id, request.package_weight_kg)
        outbound_wh = self._actual_wh(outbound_wh, request.request_id)

        self.log_event("MISSION_DISPATCH", drone.drone_id, f"Departing to {dest_id} with {request.request_id}", drone.battery.current_soc)
        yield self.env.timeout(out_time_min)

        drone.total_energy_drawn_wh += min(outbound_wh, drone.battery.remaining_energy_wh)
        survived = drone.battery.discharge(outbound_wh)
        drone.total_energy_consumed_wh += outbound_wh
        drone.total_distance_km += dist_km
        drone.total_flight_time_min += out_time_min

        if not survived:
            # Catastrophic failure: battery drained to 0 in outbound flight!
            failure_time = round(self.env.now, 2)
            drone.status = DroneStatus.FAILED_OUT_OF_BATTERY
            drone.failure_time_min = failure_time
            drone.failed_missions += 1
            request.status = "FAILED"
            request.mission_status = "OUTBOUND_FAILED"
            request.failure_time_min = failure_time
            if request not in self.failed_orders and request not in self.completed_orders:
                self.failed_orders.append(request)
            if request not in self.failed_missions:
                self.failed_missions.append(request)
            self.log_event("MISSION_FAILED", drone.drone_id, f"Battery depleted mid-flight to {dest_id}!", 0.0)
            return

        # Delivery successful at destination
        drone.current_node = dest_id
        request.status = "DELIVERED"
        request.delivery_time_min = round(self.env.now, 2)
        if request not in self.completed_orders and request not in self.failed_orders:
            self.completed_orders.append(request)
        drone.total_deliveries += 1
        self.log_event("PACKAGE_DELIVERED", drone.drone_id, f"Package {request.request_id} delivered at {dest_id}", drone.battery.current_soc)

        # --- INBOUND LEG (EMPTY RETURN OR BACKHAUL PICKUP) ---
        drone.status = DroneStatus.RETURNING
        request.mission_status = "RETURNING"
        backhaul_choice = self._try_select_backhaul(drone, dest_id)

        if backhaul_choice is not None:
            donor_id, bh_cat = backhaul_choice
            bh_weight = self.inventory_manager.unit_weight_kg
            self._inbound_restocks[bh_cat] = self._inbound_restocks.get(bh_cat, 0) + 1
            self.inventory_manager.backhaul_pickups += 1
            bh_released = False
            try:
                if donor_id != dest_id:
                    detour_km = self.network.get_distance_km(dest_id, donor_id)
                    detour_min, detour_wh = self._leg(drone, dest_id, donor_id, 0.0)
                    yield self.env.timeout(detour_min)
                    drone.total_energy_drawn_wh += min(detour_wh, drone.battery.remaining_energy_wh)
                    survived = drone.battery.discharge(detour_wh)
                    drone.total_energy_consumed_wh += detour_wh
                    drone.total_distance_km += detour_km
                    drone.total_flight_time_min += detour_min
                    if not survived:
                        self._record_return_failure(drone, request, f"Battery died detouring to backhaul donor {donor_id}!")
                        return
                    drone.current_node = donor_id

                self.log_event("BACKHAUL_PICKUP", drone.drone_id, f"Backhaul pickup of 1 {bh_cat} unit at {donor_id}", drone.battery.current_soc)
                bh_dist_km = self.network.get_distance_km(donor_id, depot_id)
                bh_time_min, bh_return_wh = self._leg(drone, donor_id, depot_id, bh_weight)
                yield self.env.timeout(bh_time_min)
                drone.total_energy_drawn_wh += min(bh_return_wh, drone.battery.remaining_energy_wh)
                survived = drone.battery.discharge(bh_return_wh)
                drone.total_energy_consumed_wh += bh_return_wh
                drone.total_distance_km += bh_dist_km
                drone.total_flight_time_min += bh_time_min
                if not survived:
                    self._record_return_failure(drone, request, f"Battery died on backhaul return from {donor_id}!")
                    return

                self.inventory_manager.restock_hub(bh_cat, 1)
                self._inbound_restocks[bh_cat] = max(0, self._inbound_restocks.get(bh_cat, 1) - 1)
                bh_released = True
                self.log_event("HUB_RESTOCKED", drone.drone_id, f"Backhaul restocked 1 {bh_cat} unit from {donor_id}", drone.battery.current_soc)
            finally:
                if not bh_released:
                    self._inbound_restocks[bh_cat] = max(0, self._inbound_restocks.get(bh_cat, 1) - 1)
        else:
            ret_time_min, return_wh = self._leg(drone, dest_id, depot_id, 0.0)
            return_wh = self._actual_wh(return_wh, request.request_id)

            yield self.env.timeout(ret_time_min)
            drone.total_energy_drawn_wh += min(return_wh, drone.battery.remaining_energy_wh)
            survived = drone.battery.discharge(return_wh)
            drone.total_energy_consumed_wh += return_wh
            drone.total_distance_km += dist_km
            drone.total_flight_time_min += ret_time_min

            if not survived:
                self._record_return_failure(drone, request, "Battery died on return journey to depot!")
                return

        drone.current_node = depot_id
        drone.completed_missions += 1
        request.mission_status = "COMPLETED"
        request.return_time_min = round(self.env.now, 2)
        if request not in self.completed_missions:
            self.completed_missions.append(request)
        self.log_event("RETURNED_TO_DEPOT", drone.drone_id, f"Safely returned to depot with SoC: {drone.battery.current_soc*100:.1f}%", drone.battery.current_soc)

        yield from self._charge_if_needed(drone)

    def _try_select_backhaul(self, drone: Drone, dest_id: str):
        """Evaluates whether an eligible return-leg backhaul pickup exists and is safe."""
        if self.inventory_manager is None or not self.inventory_manager.enable_transshipment:
            return None

        active_inbound = {k for k, v in self._inbound_restocks.items() if v > 0}
        candidate = self.inventory_manager.select_backhaul(dest_id, self.network, self.pending_orders, active_inbound)
        if candidate is None:
            return None

        donor_id, bh_cat = candidate
        depot_id = self.network.get_depot_id()
        bh_weight = self.inventory_manager.unit_weight_kg

        required_wh = 0.0
        if donor_id != dest_id:
            required_wh += self._leg(drone, dest_id, donor_id, 0.0)[1]
        required_wh += self._leg(drone, donor_id, depot_id, bh_weight)[1]

        if not math.isfinite(required_wh):
            return None
        if isinstance(self.dispatcher, BatteryAwareDispatcher):
            projected_soc = drone.battery.current_soc - (required_wh / drone.specs.battery_capacity_wh)
            if projected_soc < drone.specs.min_reserve_soc:
                return None

        if not self.inventory_manager.reserve_donor_stock(donor_id, bh_cat):
            return None
        return donor_id, bh_cat

    def _record_return_failure(self, drone: Drone, request: DeliveryRequest, message: str) -> None:
        failure_time = round(self.env.now, 2)
        drone.status = DroneStatus.FAILED_OUT_OF_BATTERY
        drone.failure_time_min = failure_time
        drone.failed_missions += 1
        request.mission_status = "RETURN_FAILED"
        request.failure_time_min = failure_time
        if request not in self.return_failures:
            self.return_failures.append(request)
        if request not in self.failed_missions:
            self.failed_missions.append(request)
        self.log_event("RETURN_FAILED", drone.drone_id, message, 0.0)

    def _charge_if_needed(self, drone: Drone):
        """Queues drone at the depot charging station when below threshold and restores IDLE."""
        if drone.battery.current_soc < self.recharge_threshold_soc:
            yield from self._charge_to_full(drone)

        drone.current_request_id = None
        drone.status = DroneStatus.IDLE
        self.log_event("DRONE_AVAILABLE", drone.drone_id, "Drone back in IDLE status at depot", drone.battery.current_soc)

    def _charge_to_full(self, drone: Drone):
        """Queues for a bay (FIFO, SoC-dependent deterministic service time) and charges to 100%."""
        drone.status = DroneStatus.WAITING_FOR_CHARGER
        wait_start = self.env.now
        self.log_event("CHARGING_QUEUE_ENTER", drone.drone_id, "Queuing for depot charging bay", drone.battery.current_soc)

        with self.charging_station.request() as req_bay:
            yield req_bay  # Enqueued until a charging bay is available
            wait_duration = self.env.now - wait_start
            drone.total_charging_wait_min += wait_duration

            drone.status = DroneStatus.CHARGING
            self.log_event("CHARGING_STARTED", drone.drone_id, f"Acquired charging bay after {wait_duration:.1f}min wait", drone.battery.current_soc)

            # Recharge to 100%
            energy_needed_wh = drone.specs.battery_capacity_wh * (1.0 - drone.battery.current_soc)
            charge_time_hr = energy_needed_wh / (drone.specs.recharge_power_w * drone.specs.charging_efficiency)
            charge_time_min = charge_time_hr * 60.0

            yield self.env.timeout(charge_time_min)
            drone.battery.recharge(energy_needed_wh)
            self.log_event("CHARGING_COMPLETED", drone.drone_id, "Recharged to 100% capacity", drone.battery.current_soc)

    def _feasible_when_full(self, request: DeliveryRequest) -> bool:
        """True if the dispatcher would accept this request with a fully charged drone."""
        if not self.recharge_when_infeasible or not self.drones:
            return False
        probe = Drone("PROBE", specs=self.drones[0].specs, current_node=self.network.get_depot_id())
        return self.dispatcher.select_drone_for_request(request, [probe], self.network, self.weather) is not None

    def _recharge_starved_drones(self, energy_blocked: bool) -> None:
        """
        Sends idle, partly discharged drones to charge when waiting work exists that no idle drone
        can accept. Without this, a drone above `recharge_threshold_soc` but below the energy a far
        village needs stays idle forever.
        """
        if not (self.recharge_when_infeasible and energy_blocked):
            return
        for drone in self.drones:
            if drone.is_available() and drone.battery.current_soc < 0.999:
                drone.status = DroneStatus.WAITING_FOR_CHARGER
                self.env.process(self._forced_charge(drone))

    def _forced_charge(self, drone: Drone):
        yield from self._charge_to_full(drone)
        drone.status = DroneStatus.IDLE
        self.log_event("DRONE_AVAILABLE", drone.drone_id, "Recharged for a far mission", drone.battery.current_soc)

    def get_event_log_df(self) -> pd.DataFrame:
        return pd.DataFrame(self.events_log)

    def get_summary_metrics(self) -> Dict[str, Any]:
        """Calculates global simulation performance indicators."""
        total_orders = len(self.requests)
        delivered_orders = len(self.completed_orders)
        failed_orders = len(self.failed_orders)
        completed_missions = len(self.completed_missions)
        failed_missions = len(self.failed_missions)
        return_leg_failures = len(self.return_failures)
        failed_drones = sum(1 for d in self.drones if d.status == DroneStatus.FAILED_OUT_OF_BATTERY)

        success_rate = (delivered_orders / total_orders * 100.0) if total_orders > 0 else 0.0
        mission_success_rate = (completed_missions / total_orders * 100.0) if total_orders > 0 else 0.0

        turnaround_times = [
            (r.delivery_time_min - r.arrival_time_min)
            for r in self.completed_orders
            if r.delivery_time_min is not None
        ]
        avg_turnaround = (sum(turnaround_times) / len(turnaround_times)) if turnaround_times else 0.0
        total_energy = sum(d.total_energy_consumed_wh for d in self.drones)
        total_distance = sum(d.total_distance_km for d in self.drones)
        total_charging_wait = sum(d.total_charging_wait_min for d in self.drones)
        total_flight_time = sum(d.total_flight_time_min for d in self.drones)

        sim_horizon_min = float(self.env.now)
        fleet_capacity_min = len(self.drones) * sim_horizon_min
        drone_utilization = (
            min(100.0, (total_flight_time / fleet_capacity_min) * 100.0)
            if fleet_capacity_min > 0.0 else 0.0
        )

        return {
            "algorithm": self.dispatcher.name,
            "weather_scenario": self.weather.name,
            "total_orders": total_orders,
            "delivered_orders": delivered_orders,
            "failed_orders": failed_orders,
            "completed_missions": completed_missions,
            "failed_missions": failed_missions,
            "return_leg_failures": return_leg_failures,
            "failed_drones": failed_drones,
            "success_rate_pct": round(success_rate, 1),
            "mission_success_rate_pct": round(mission_success_rate, 1),
            "avg_delivery_time_min": round(avg_turnaround, 2),
            "total_energy_consumed_wh": round(total_energy, 2),
            "total_distance_km": round(total_distance, 2),
            "total_charging_wait_min": round(total_charging_wait, 2),
            "drone_utilization_pct": round(drone_utilization, 2),
        }


_WEATHER_ALIASES = {
    "temperate": "Temperate (Spring/Winter)",
    "moderate": "Moderate Summer",
    "extreme": "Extreme Monsoon / Heatwave",
    "flood": "Flood Relief (Monsoon Storm)",
}


def _resolve_weather_scenario(weather_arg: str):
    """Resolves a CLI weather alias or full scenario key to a WeatherScenario."""
    from src.config import WEATHER_SCENARIOS

    normalized = weather_arg.strip().lower()
    if normalized in _WEATHER_ALIASES:
        return WEATHER_SCENARIOS[_WEATHER_ALIASES[normalized]]
    for key, scenario in WEATHER_SCENARIOS.items():
        if key.lower() == normalized or scenario.name.lower() == normalized:
            return scenario
    valid_options = ", ".join(sorted(_WEATHER_ALIASES.keys()))
    raise ValueError(f"Unknown weather scenario '{weather_arg}'. Choose one of: {valid_options}")


def _build_cli_parser():
    """Builds the argument parser for headless simulation runs."""
    import argparse

    parser = argparse.ArgumentParser(
        prog="python -m src.simulation",
        description="Run a headless multi-drone delivery discrete-event simulation and print summary metrics.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed for synthetic order generation (default: 42).")
    parser.add_argument(
        "--policy",
        choices=("both", "bapa", "fcfs"),
        default="both",
        help="Dispatching policy to evaluate (default: both).",
    )
    parser.add_argument(
        "--weather",
        default="temperate",
        help="Weather scenario: temperate, moderate, extreme, or full scenario name (default: temperate).",
    )
    parser.add_argument("--fleet-size", type=int, default=4, help="Number of drones in fleet (default: 4).")
    parser.add_argument("--charging-bays", type=int, default=2, help="Number of depot charging bays (default: 2).")
    parser.add_argument("--requests", type=int, default=25, help="Number of synthetic delivery requests (default: 25).")
    parser.add_argument("--arrival-rate", type=float, default=6.0, help="Poisson arrival rate in orders/hour (default: 6.0).")
    parser.add_argument("--duration", type=float, default=480.0, help="Simulation horizon in minutes (default: 480.0).")
    parser.add_argument(
        "--recharge-threshold",
        type=float,
        default=0.50,
        help="SoC threshold below which returning drones recharge (default: 0.50).",
    )
    parser.add_argument("--json", action="store_true", help="Print summary metrics as JSON.")
    return parser


def _format_summary_block(metrics: Dict[str, Any]) -> str:
    """Formats a single simulation summary metrics dictionary for terminal output."""
    return "\n".join([
        f"--- {metrics['algorithm']} ---",
        f"  Total Orders          : {metrics['total_orders']}",
        f"  Delivered Orders      : {metrics['delivered_orders']} ({metrics['success_rate_pct']:.1f}%)",
        f"  Completed Missions    : {metrics['completed_missions']} ({metrics['mission_success_rate_pct']:.1f}%)",
        f"  Failed Orders         : {metrics['failed_orders']}",
        f"  Failed Missions       : {metrics['failed_missions']} (Return-Leg: {metrics['return_leg_failures']})",
        f"  Lost Drones           : {metrics['failed_drones']}",
        f"  Avg Delivery Time     : {metrics['avg_delivery_time_min']:.2f} min",
        f"  Total Energy Consumed : {metrics['total_energy_consumed_wh']:.2f} Wh",
        f"  Total Distance        : {metrics['total_distance_km']:.2f} km",
        f"  Charging Queue Wait   : {metrics['total_charging_wait_min']:.2f} min",
        f"  Drone Utilization     : {metrics['drone_utilization_pct']:.2f}%",
    ])


def main(argv=None) -> int:
    """CLI entry point for headless execution via `python -m src.simulation`."""
    import copy
    import json
    from src.algorithms import BatteryAwareDispatcher, FCFSDispatcher
    from src.config import DroneSpecs
    from src.generator import generate_synthetic_requests

    parser = _build_cli_parser()
    args = parser.parse_args(argv)

    if args.fleet_size < 1:
        parser.error("--fleet-size must be >= 1")
    if args.charging_bays < 1:
        parser.error("--charging-bays must be >= 1")
    if args.requests < 0:
        parser.error("--requests must be >= 0")
    if args.arrival_rate <= 0:
        parser.error("--arrival-rate must be > 0")
    if args.duration <= 0:
        parser.error("--duration must be > 0")
    if not 0.0 <= args.recharge_threshold <= 1.0:
        parser.error("--recharge-threshold must be between 0.0 and 1.0")

    try:
        weather = _resolve_weather_scenario(args.weather)
    except ValueError as exc:
        parser.error(str(exc))

    network = DumkiNetwork()
    specs = DroneSpecs()
    base_requests = generate_synthetic_requests(
        network=network,
        num_requests=args.requests,
        arrival_rate_per_hour=args.arrival_rate,
        random_seed=args.seed,
    )

    policy_map = {
        "fcfs": (FCFSDispatcher,),
        "bapa": (BatteryAwareDispatcher,),
        "both": (FCFSDispatcher, BatteryAwareDispatcher),
    }

    results = []
    for dispatcher_cls in policy_map[args.policy]:
        fleet = [Drone(drone_id=f"DRONE-{i+1:02d}", specs=specs) for i in range(args.fleet_size)]
        sim = DroneDeliverySimulation(
            network=network,
            drones=fleet,
            requests=copy.deepcopy(base_requests),
            dispatcher=dispatcher_cls(),
            weather=weather,
            num_charging_bays=args.charging_bays,
            recharge_threshold_soc=args.recharge_threshold,
        )
        sim.run(max_duration_min=args.duration)
        results.append(sim.get_summary_metrics())

    if args.json:
        payload = {
            "config": {
                "seed": args.seed,
                "weather": weather.name,
                "climate_multiplier": weather.climate_multiplier,
                "fleet_size": args.fleet_size,
                "charging_bays": args.charging_bays,
                "requests": args.requests,
                "arrival_rate_per_hour": args.arrival_rate,
                "duration_min": args.duration,
                "recharge_threshold_soc": args.recharge_threshold,
            },
            "summaries": results,
        }
        print(json.dumps(payload, indent=2))
        return 0

    print("=== Climate-Aware Urban Drone Network (Headless Simulation) ===")
    print(
        f"Seed: {args.seed} | Weather: {weather.name} ({weather.climate_multiplier:.3f}x) | "
        f"Fleet: {args.fleet_size} drones | Charging Bays: {args.charging_bays}"
    )
    print(
        f"Orders: {args.requests} ({args.arrival_rate:.1f}/hr) | Horizon: {args.duration:.1f} min | "
        f"Recharge Threshold: {args.recharge_threshold * 100:.0f}%"
    )
    for summary in results:
        print()
        print(_format_summary_block(summary))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

