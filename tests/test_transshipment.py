"""
Automated tests for Node Inventory, Lateral Transshipment, and Return-Leg Backhaul.
"""
from src.inventory import InventoryManager
from src.models import DeliveryRequest, Drone
from src.simulation import DroneDeliverySimulation


def test_inventory_initializes_hub_and_all_delivery_nodes(network):
    """Verifies initial stock for medicine/food/general across DEPOT-PSTU and 10 nodes."""
    inv = InventoryManager.from_network(
        network,
        hub_initial_stock={"medicine": 4, "food": 5, "general": 6},
        node_initial_stock={"medicine": 2, "food": 2, "general": 2},
    )
    depot_id = network.get_depot_id()
    assert inv.get_hub_stock("medicine") == 4
    assert inv.get_hub_stock("food") == 5
    assert inv.get_hub_stock("general") == 6
    assert len(inv.stock) == 11
    for node_id in network.delivery_nodes:
        assert inv.get_node_stock(node_id, "medicine") == 2
        assert inv.get_node_stock(node_id, "food") == 2
        assert inv.get_node_stock(node_id, "general") == 2
    assert inv.find_nearest_donor("medicine", depot_id, network) == "LOC-PSTU-MED"


def test_transshipment_off_leaves_stockout_orders_unfulfilled(
    network, drone_fleet: list[Drone], bapa_dispatcher, temperate_weather
):
    """When transshipment is OFF and hub has 1 medicine unit, a 2nd medicine order stocks out."""
    inv = InventoryManager.from_network(
        network,
        hub_initial_stock={"medicine": 1, "food": 0, "general": 0},
        node_initial_stock={"medicine": 2, "food": 0, "general": 0},
        enable_transshipment=False,
    )
    requests = [
        DeliveryRequest("REQ-INV-1", "LOC-PSTU-CSE", arrival_time_min=0.0, package_weight_kg=1.0, category="medicine"),
        DeliveryRequest("REQ-INV-2", "LOC-PSTU-HALLS", arrival_time_min=2.0, package_weight_kg=1.0, category="medicine"),
    ]
    sim = DroneDeliverySimulation(
        network=network,
        drones=drone_fleet,
        requests=requests,
        dispatcher=bapa_dispatcher,
        weather=temperate_weather,
        inventory_manager=inv,
    )
    sim.run(max_duration_min=60.0)

    assert len(sim.completed_orders) == 1
    assert len(sim.pending_orders) == 1
    assert inv.lateral_transshipments == 0
    assert inv.backhaul_pickups == 0


def test_transshipment_on_fetches_from_nearest_node_when_hub_empty(
    network, single_drone: Drone, bapa_dispatcher, temperate_weather
):
    """When hub starts at 0 medicine stock, Transshipment ON fetches from nearest donor and delivers."""
    inv = InventoryManager.from_network(
        network,
        hub_initial_stock={"medicine": 0, "food": 0, "general": 0},
        node_initial_stock={"medicine": 1, "food": 0, "general": 0},
        enable_transshipment=True,
    )
    req = DeliveryRequest("REQ-LAT-1", "LOC-DUMKI-HOSP", arrival_time_min=0.0, package_weight_kg=1.0, category="medicine")
    sim = DroneDeliverySimulation(
        network=network,
        drones=[single_drone],
        requests=[req],
        dispatcher=bapa_dispatcher,
        weather=temperate_weather,
        inventory_manager=inv,
    )
    sim.run(max_duration_min=60.0)

    event_types = [e["event_type"] for e in sim.events_log]
    assert "LATERAL_DISPATCH" in event_types
    assert "HUB_RESTOCKED" in event_types
    assert "PACKAGE_DELIVERED" in event_types
    assert inv.lateral_transshipments == 1
    assert len(sim.completed_orders) == 1
    assert len(sim.pending_orders) == 0


def test_backhaul_pickup_on_return_leg_restocks_hub_and_adds_payload_energy(
    network, single_drone: Drone, bapa_dispatcher, temperate_weather
):
    """
    Verifies a drone returning from a delivery picks up backhaul stock at the destination,
    restocks hub inventory, and consumes more energy than an empty return.
    """
    # Run 1: Transshipment OFF (empty return)
    inv_off = InventoryManager.from_network(
        network,
        hub_initial_stock={"medicine": 1, "food": 0, "general": 0},
        node_initial_stock={"medicine": 2, "food": 0, "general": 0},
        enable_transshipment=False,
    )
    d_off = Drone("DRONE-01", single_drone.specs)
    req_off = DeliveryRequest("REQ-BH-1", "LOC-DUMKI-HOSP", arrival_time_min=0.0, package_weight_kg=1.0, category="medicine")
    sim_off = DroneDeliverySimulation(network, [d_off], [req_off], bapa_dispatcher, temperate_weather, inventory_manager=inv_off)
    sim_off.run(max_duration_min=60.0)

    # Run 2: Transshipment ON (backhaul pickup on return leg)
    inv_on = InventoryManager.from_network(
        network,
        hub_initial_stock={"medicine": 1, "food": 0, "general": 0},
        node_initial_stock={"medicine": 2, "food": 0, "general": 0},
        enable_transshipment=True,
        hub_restock_threshold=1,
    )
    d_on = Drone("DRONE-01", single_drone.specs)
    req_on = DeliveryRequest("REQ-BH-1", "LOC-DUMKI-HOSP", arrival_time_min=0.0, package_weight_kg=1.0, category="medicine")
    sim_on = DroneDeliverySimulation(network, [d_on], [req_on], bapa_dispatcher, temperate_weather, inventory_manager=inv_on)
    sim_on.run(max_duration_min=60.0)

    event_types = [e["event_type"] for e in sim_on.events_log]
    assert "BACKHAUL_PICKUP" in event_types
    assert "HUB_RESTOCKED" in event_types
    assert inv_on.backhaul_pickups == 1
    assert inv_on.get_hub_stock("medicine") == 1  # Consumed 1, restocked 1 via backhaul
    assert d_on.total_energy_consumed_wh > d_off.total_energy_consumed_wh
