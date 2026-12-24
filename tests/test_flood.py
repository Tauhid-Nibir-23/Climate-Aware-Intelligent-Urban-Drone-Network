"""
Automated tests for the Flood Relief scenario:
- "Flood" weather scenario higher battery multiplier (rain + strong wind)
- 30-minute network-outage batch arrival generation
- Priority ordering (medicine > food > general) during dispatch
"""
from src.config import WEATHER_SCENARIOS
from src.generator import generate_flood_relief_requests
from src.models import DeliveryRequest, Drone
from src.simulation import DroneDeliverySimulation


def test_flood_weather_has_highest_climate_multiplier():
    """Verifies the Flood scenario multiplier exceeds Temperate, Moderate, and Extreme Heatwave."""
    flood = WEATHER_SCENARIOS["Flood Relief (Monsoon Storm)"]
    assert flood.name == "Flood"
    assert flood.rain_penalty > 0.0
    assert flood.climate_multiplier > WEATHER_SCENARIOS["Extreme Monsoon / Heatwave"].climate_multiplier
    assert flood.climate_multiplier == 1.57


def test_flood_requests_batch_every_30_min_and_assign_categories(network):
    """Verifies 30-minute outage batching and valid medicine/food/general priority ranks."""
    reqs = generate_flood_relief_requests(
        network=network,
        num_requests=30,
        arrival_rate_per_hour=8.0,
        batch_interval_min=30.0,
        random_seed=42,
    )
    assert len(reqs) == 30
    categories = {r.category for r in reqs}
    assert categories.issubset({"medicine", "food", "general"})
    assert len(categories) == 3

    for r in reqs:
        assert r.arrival_time_min >= 30.0
        assert r.arrival_time_min % 30.0 == 0.0

    med = DeliveryRequest("R-M", "LOC-PSTU-CSE", 30.0, 1.0, category="medicine")
    food = DeliveryRequest("R-F", "LOC-PSTU-CSE", 30.0, 1.0, category="food")
    gen = DeliveryRequest("R-G", "LOC-PSTU-CSE", 30.0, 1.0, category="general")
    assert med.priority_rank < food.priority_rank < gen.priority_rank


def test_priority_dispatch_orders_medicine_before_food_before_general(
    network, single_drone: Drone, bapa_dispatcher
):
    """
    Verifies that when general, food, and medicine requests arrive together in one
    30-minute batch, prioritize_by_category=True dispatches medicine -> food -> general.
    """
    flood = WEATHER_SCENARIOS["Flood Relief (Monsoon Storm)"]
    requests = [
        DeliveryRequest("REQ-GEN", "LOC-PSTU-CSE", arrival_time_min=30.0, package_weight_kg=0.8, category="general"),
        DeliveryRequest("REQ-FOOD", "LOC-PSTU-MED", arrival_time_min=30.0, package_weight_kg=0.8, category="food"),
        DeliveryRequest("REQ-MED", "LOC-PSTU-HALLS", arrival_time_min=30.0, package_weight_kg=0.8, category="medicine"),
    ]

    sim = DroneDeliverySimulation(
        network=network,
        drones=[single_drone],
        requests=requests,
        dispatcher=bapa_dispatcher,
        weather=flood,
        prioritize_by_category=True,
    )
    sim.run(max_duration_min=90.0)

    dispatched_order = [
        e["details"]
        for e in sim.events_log
        if e["event_type"] == "MISSION_DISPATCH"
    ]
    assert len(dispatched_order) == 3
    assert "REQ-MED" in dispatched_order[0]
    assert "REQ-FOOD" in dispatched_order[1]
    assert "REQ-GEN" in dispatched_order[2]
