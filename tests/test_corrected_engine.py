"""Regression tests for the recharge fix, ground-speed wind model and energy-error option."""
import math
from dataclasses import replace
import pytest
from src.algorithms import BatteryAwareDispatcher
from src.config import WEATHER_SCENARIOS, DroneSpecs
from src.generator import generate_flood_relief_requests
from src.inventory import InventoryManager
from src.models import Drone
from src.network import DumkiNetwork
from src.physics import ground_speed_mps, leg_time_and_energy

FLOOD = WEATHER_SCENARIOS["Flood Relief (Monsoon Storm)"]
from src.simulation import DroneDeliverySimulation


def _run(seed=404, inventory=None, **kw):
    net = DumkiNetwork()
    reqs = generate_flood_relief_requests(net, 40, 8.0, random_seed=seed)
    sim = DroneDeliverySimulation(net, [Drone(f"D{i}") for i in range(4)], reqs, BatteryAwareDispatcher(), FLOOD,
                                  num_charging_bays=2, recharge_threshold_soc=0.35, prioritize_by_category=True,
                                  inventory_manager=inventory, **kw)
    sim.run(480.0)
    return sim


def test_seed_404_starvation_exists_without_fix():
    sim = _run()
    assert len(sim.completed_orders) == 30
    assert all(d.is_available() and 0.35 <= d.battery.current_soc < 1.0 for d in sim.drones)


def test_seed_404_starvation_removed_by_fix():
    sim = _run(recharge_when_infeasible=True)
    assert len(sim.completed_missions) == 40
    assert min(e["soc"] for e in sim.events_log if e["event_type"] == "RETURNED_TO_DEPOT") >= 0.20 - 1e-3


@pytest.mark.parametrize("wind_from,expected", [(0, 4.0), (180, 20.0), (90, math.sqrt(80.0))])
def test_wind_triangle(wind_from, expected):
    assert ground_speed_mps(12.0, 8.0, wind_from, 0.0) == pytest.approx(expected)


def test_headwind_at_airspeed_is_unflyable():
    assert ground_speed_mps(12.0, 12.0, 0, 0) == 0.0


def test_ground_speed_model_equals_legacy_without_wind():
    net, specs = DumkiNetwork(), DroneSpecs()
    calm = replace(FLOOD, headwind_mps=0.0)
    args = (specs, "DEPOT-PSTU", "LOC-ANGARIA", 1.0)
    assert leg_time_and_energy(net, calm, *args) == pytest.approx(
        leg_time_and_energy(net, replace(calm, wind_model="ground_speed"), *args))


def test_energy_error_is_reproducible_and_changes_outcome():
    a, b, c = _run(energy_error_sd=0.1, energy_error_seed=1), _run(energy_error_sd=0.1, energy_error_seed=1), _run()
    assert a.get_summary_metrics() == b.get_summary_metrics()
    assert a.get_summary_metrics() != c.get_summary_metrics()


def test_inventory_is_conserved():
    inv = InventoryManager.from_network(DumkiNetwork(), enable_transshipment=True)
    start = sum(sum(v.values()) for v in inv.stock.values())
    sim = _run(inventory=inv, recharge_when_infeasible=True)
    assert all(d.is_available() for d in sim.drones)
    assert sum(sum(v.values()) for v in inv.stock.values()) + len(sim.completed_orders) == start
