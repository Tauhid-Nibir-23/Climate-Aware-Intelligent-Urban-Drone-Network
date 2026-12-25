"""Tests for the additive metric fields and the sourced coordinate file."""
import json
from dataclasses import replace

import pytest

from src.algorithms import BatteryAwareDispatcher, FCFSDispatcher
from src.config import DATA_DIR, NODES_FILE, WeatherScenario
from src.generator import generate_flood_relief_requests
from src.models import Drone, DroneStatus
from src.network import DumkiNetwork
from src.simulation import DroneDeliverySimulation

VERIFIED_FILE = DATA_DIR / "dumki_nodes_verified.json"
SEEDS = [1000, 1001, 1002]


def _run(network, dispatcher, seed, wind=8.0, **kw):
    weather = WeatherScenario("Flood", 30.0, wind, "", rain_penalty=0.18, wind_model="ground_speed", wind_from_deg=45.0)
    reqs = generate_flood_relief_requests(network, 40, 8.0, random_seed=seed)
    sim = DroneDeliverySimulation(network, [Drone(f"D{i}") for i in range(4)], reqs, dispatcher, weather,
                                  num_charging_bays=2, recharge_threshold_soc=0.35, prioritize_by_category=True, **kw)
    sim.run(480.0)
    return sim


def _lost(sim):
    return [d for d in sim.drones if d.status == DroneStatus.FAILED_OUT_OF_BATTERY]


@pytest.mark.parametrize("seed", SEEDS)
def test_orders_are_placed_at_most_one_batch_before_release(network, seed):
    for r in generate_flood_relief_requests(network, 40, 8.0, random_seed=seed):
        assert -0.01 <= r.arrival_time_min - r.placed_time_min <= 30.01


@pytest.mark.parametrize("seed", SEEDS)
def test_batching_changes_only_release_time_and_deadline(network, seed):
    batched = generate_flood_relief_requests(network, 40, 8.0, random_seed=seed)
    direct = generate_flood_relief_requests(network, 40, 8.0, batch_interval_min=None, random_seed=seed)
    for b, d in zip(batched, direct, strict=True):
        assert d.placed_time_min == d.arrival_time_min
        # The deadline allowance is the same random draw; only its starting point moves
        assert b.urgency_deadline_min - b.arrival_time_min == pytest.approx(
            d.urgency_deadline_min - d.arrival_time_min, abs=0.021)
        assert replace(b, arrival_time_min=0, urgency_deadline_min=0) == replace(d, arrival_time_min=0, urgency_deadline_min=0)


@pytest.mark.parametrize("seed", SEEDS)
def test_drawn_energy_equals_consumed_when_no_drone_is_lost(network, seed):
    sim = _run(network, BatteryAwareDispatcher(), seed)
    assert not _lost(sim)
    for d in sim.drones:
        assert d.total_energy_drawn_wh > 0.0
        assert d.total_energy_drawn_wh == pytest.approx(d.total_energy_consumed_wh)


@pytest.mark.parametrize("seed", SEEDS)
def test_drawn_energy_is_lower_only_for_lost_drones(network, seed):
    sim = _run(network, FCFSDispatcher(), seed, wind=10.0)
    lost = _lost(sim)
    assert lost
    for d in sim.drones:
        assert d.total_energy_drawn_wh <= d.total_energy_consumed_wh + 1e-9
    for d in lost:
        assert d.total_energy_drawn_wh < d.total_energy_consumed_wh


@pytest.mark.parametrize("seed", SEEDS)
def test_recharge_rule_does_not_change_fcfs(network, seed):
    without = _run(network, FCFSDispatcher(), seed)
    with_rule = _run(network, FCFSDispatcher(), seed, recharge_when_infeasible=True)
    assert without.events_log == with_rule.events_log


def test_verified_nodes_differ_from_original_only_in_position_and_provenance():
    old, new = (json.loads(p.read_text(encoding="utf-8")) for p in (NODES_FILE, VERIFIED_FILE))
    for group in ("depots", "delivery_nodes"):
        # Order matters: the generator draws destinations by position
        assert [n["id"] for n in old[group]] == [n["id"] for n in new[group]]
        for o, n in zip(old[group], new[group]):
            assert n["source"] and n["status"] in {"verified", "stand-in", "pending"}
            drop = {"lat", "lon", "source", "status"}
            assert {k: v for k, v in o.items() if k not in drop} == {k: v for k, v in n.items() if k not in drop}


def test_verified_nodes_load_through_existing_argument():
    net = DumkiNetwork(nodes_file=str(VERIFIED_FILE))
    assert len(net.delivery_nodes) == 10
    assert net.get_distance_km("DEPOT-PSTU", "LOC-DUMKI-BAZAR") < 0.2
