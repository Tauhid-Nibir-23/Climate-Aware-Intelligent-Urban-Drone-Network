"""
Shows why the archived transshipment experiment cannot support a paper claim yet.
Counts orders sent to villages that already stock the item, and backhauls that carry away the
category just delivered. Run from the repository root: python results/check_transshipment_logic.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from results.run_transshipment import (BatteryAwareDispatcher, Drone, DroneDeliverySimulation, DroneSpecs, DumkiNetwork,
                                       InventoryManager, WEATHER_SCENARIOS, generate_flood_relief_requests)

net, weather = DumkiNetwork(), WEATHER_SCENARIOS["Moderate Summer"]
missions = had_stock = backhauls = same_item = 0
for seed in range(1000, 1100):
    reqs = generate_flood_relief_requests(net, 30, 6.0, batch_interval_min=None, random_seed=seed)
    by_id = {r.request_id: r for r in reqs}
    inv = InventoryManager.from_network(net, enable_transshipment=True)
    sim = DroneDeliverySimulation(net, [Drone(f"D{i}", DroneSpecs()) for i in range(4)], reqs, BatteryAwareDispatcher(),
                                  weather, 2, 0.5, True, inv)
    select, fly = sim._try_select_backhaul, sim._drone_mission_process

    def spy_select(drone, dest):
        global backhauls, same_item
        choice = select(drone, dest)
        if choice:
            backhauls += 1
            same_item += choice == (dest, by_id[drone.current_request_id].category)
        return choice

    def spy_fly(drone, req):
        global missions, had_stock
        missions += 1
        had_stock += inv.get_node_stock(req.destination_node, req.category) > 0
        return fly(drone, req)

    sim._try_select_backhaul, sim._drone_mission_process = spy_select, spy_fly
    sim.run(480.0)
print(f"Missions to a village that already had the item: {had_stock}/{missions} ({100*had_stock/missions:.1f}%)")
print(f"Backhauls removing the item just delivered there: {same_item}/{backhauls} ({100*same_item/backhauls:.1f}%)")
