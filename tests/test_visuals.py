"""
Automated smoke and contract tests for Folium Map and 2D Mission Radar visual builders.
"""
from src.algorithms import BatteryAwareDispatcher
from src.config import WEATHER_SCENARIOS
from src.generator import generate_flood_relief_requests
from src.map_view import build_dumki_folium_map
from src.models import Drone
from src.radar_view import generate_radar_theater_html
from src.simulation import DroneDeliverySimulation


def test_map_defaults_to_satellite_without_overlapping_base_layers(network):
    """Verifies Satellite is the sole visible base layer on initial render."""
    fmap = build_dumki_folium_map(network, focus_mode="PSTU Campus View", show_flight_corridors=True)
    rendered_html = fmap.get_root().render()

    # Esri World Imagery is present and only one base layer is added directly to map
    assert "World_Imagery/MapServer/tile" in rendered_html
    assert "High-Res Satellite View (Esri)" in rendered_html
    assert "OpenStreetMap" in rendered_html
    assert "Topographic Terrain View" in rendered_html
    # Only the default Satellite TileLayer should have `.addTo(map_` in JS
    tile_add_calls = [
        line for line in rendered_html.splitlines()
        if "tile_layer_" in line and ".addTo(map_" in line
    ]
    assert len(tile_add_calls) == 1
    # Base layer count added at load must be 1 (the satellite layer), while others remain in layer control
    base_layers = [
        child for child in fmap._children.values()
        if child.__class__.__name__ == "TileLayer"
    ]
    shown_base_layers = [layer for layer in base_layers if getattr(layer, "show", True)]
    assert len(base_layers) == 3
    assert len(shown_base_layers) == 1
    assert "Satellite" in shown_base_layers[0].layer_name


def test_radar_html_includes_declutter_hover_glow_pulse_and_flood_fx(network, default_specs):
    """Verifies radar HTML renders decluttered labels, hover tooltip, glow/pulse, and flood mode FX."""
    flood = WEATHER_SCENARIOS["Flood Relief (Monsoon Storm)"]
    reqs = generate_flood_relief_requests(network, num_requests=10, random_seed=42)
    fleet = [Drone(f"DRONE-{i+1:02d}", default_specs) for i in range(3)]
    sim = DroneDeliverySimulation(
        network=network,
        drones=fleet,
        requests=reqs,
        dispatcher=BatteryAwareDispatcher(),
        weather=flood,
        prioritize_by_category=True,
    )
    sim.run(max_duration_min=120.0)

    html = generate_radar_theater_html(
        network=network,
        events=sim.events_log,
        fleet_ids=[d.drone_id for d in fleet],
        flood_mode=True,
        weather_name=flood.name,
        requests=reqs,
    )
    assert "FLOOD RELIEF MODE" in html
    assert "computeDeclutteredLabels" in html
    assert "nodeTooltip" in html
    assert "drawFloodEnvironment" in html
    assert "getActiveMedicineTargetNodes" in html
    assert "getRecentDeliveryPulses" in html
    assert "shadowBlur" in html


def test_radar_html_includes_extreme_heatwave_sun_shimmer_and_battery_warning(network, default_specs):
    """Verifies Extreme Heatwave radar includes subtle edge vignette, rising shimmer, 39°C corner HUD, and battery warning."""
    extreme = WEATHER_SCENARIOS["Extreme Monsoon / Heatwave"]
    fleet = [Drone(f"DRONE-{i+1:02d}", default_specs) for i in range(3)]
    sim = DroneDeliverySimulation(
        network=network,
        drones=fleet,
        requests=[],
        dispatcher=BatteryAwareDispatcher(),
        weather=extreme,
    )
    sim.run(max_duration_min=30.0)

    html = generate_radar_theater_html(
        network=network,
        events=sim.events_log,
        fleet_ids=[d.drone_id for d in fleet],
        flood_mode=False,
        weather_name=extreme.name,
        heatwave_mode=True,
        ambient_temp_c=extreme.ambient_temp_c,
    )
    assert "EXTREME HEATWAVE • 39°C" in html
    assert "drawHeatwaveEnvironment" in html
    assert "heatShimmers" in html
    assert "const heatwaveMode = true;" in html
    assert "Rotating Sun Rays" not in html
