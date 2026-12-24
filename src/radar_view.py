"""
Cinematic 2D Mission Radar & Flight Animation Theater.
Provides a smooth 60 FPS HTML5 canvas tactical radar displaying drones taking off from PSTU,
flying across air corridors with glowing trails, delivery shockwave pulses, decluttered node
labels with hover tooltips, and Flood Relief environmental overlays (rain, floodwater,
and medicine priority red pulses).
"""
from __future__ import annotations
import json
from typing import List, Dict, Any, Optional
from src.network import DumkiNetwork


_SHORT_LABELS: Dict[str, str] = {
    "LOC-PSTU-CSE": "CSE Complex",
    "LOC-PSTU-MED": "PSTU Medical",
    "LOC-PSTU-HALLS": "Res. Halls",
    "LOC-PSTU-AGRI": "Agro Farm",
    "LOC-DUMKI-HOSP": "Dumki Hospital",
    "LOC-DUMKI-BAZAR": "Dumki Bazar",
    "LOC-LEBUKHALI": "Lebukhali Hub",
    "LOC-MURADIA": "Muradia UP",
    "LOC-PANGASHIA": "Pangashia Clinic",
    "LOC-ANGARIA": "Angaria Post",
}


def generate_radar_theater_html(
    network: DumkiNetwork,
    events: List[Dict[str, Any]],
    fleet_ids: List[str],
    flood_mode: bool = False,
    weather_name: str = "Temperate",
    requests: Optional[List[Any]] = None,
    heatwave_mode: Optional[bool] = None,
    ambient_temp_c: Optional[float] = None,
) -> str:
    """
    Builds a standalone interactive HTML5 / Canvas 2D simulation theater.
    """
    is_heatwave = heatwave_mode if heatwave_mode is not None else (weather_name == "Extreme Heatwave")
    temp_c = int(round(ambient_temp_c if ambient_temp_c is not None else (39.0 if is_heatwave else (30.0 if flood_mode else 26.0))))
    depot_id = network.get_depot_id()
    depot_info = network.depots[depot_id]

    req_category_map: Dict[str, str] = {}
    if requests:
        for req in requests:
            req_category_map[req.request_id] = getattr(req, "category", "general")

    nodes_data = {
        "depot": {
            "id": depot_id,
            "name": depot_info["name"],
            "short_name": "PSTU Central Hub",
            "lat": depot_info["lat"],
            "lon": depot_info["lon"],
        },
        "delivery_nodes": [
            {
                "id": nid,
                "name": n["name"],
                "short_name": _SHORT_LABELS.get(nid, n["name"]),
                "lat": n["lat"],
                "lon": n["lon"],
                "zone": n.get("zone", "Dumki"),
                "color": n.get("color", "blue"),
                "dist_km": round(network.get_distance_km(depot_id, nid), 2),
            }
            for nid, n in network.delivery_nodes.items()
        ],
    }

    nodes_json = json.dumps(nodes_data)
    events_json = json.dumps(events)
    fleet_json = json.dumps(fleet_ids)
    req_cat_json = json.dumps(req_category_map)
    flood_js = "true" if flood_mode else "false"
    heat_js = "true" if is_heatwave else "false"
    if flood_mode:
        weather_badge = f"🌧️ FLOOD RELIEF MODE • {temp_c}°C"
        container_border = "#0284c7"
        container_shadow = "0 8px 32px rgba(56, 189, 248, 0.20)"
        pill_bg = "rgba(2, 132, 199, 0.35)"
        pill_color = "#7dd3fc"
        pill_border = "#38bdf8"
    elif is_heatwave:
        weather_badge = f"☀️ EXTREME HEATWAVE • {temp_c}°C"
        container_border = "#ea580c"
        container_shadow = "0 8px 36px rgba(249, 115, 22, 0.25)"
        pill_bg = "rgba(234, 88, 12, 0.38)"
        pill_color = "#fed7aa"
        pill_border = "#f97316"
    else:
        weather_badge = f"🌤️ {weather_name.upper()} • {temp_c}°C"
        container_border = "#1a365d"
        container_shadow = "0 8px 32px rgba(0, 229, 255, 0.12)"
        pill_bg = "rgba(30, 41, 59, 0.8)"
        pill_color = "#cbd5e1"
        pill_border = "#475569"

    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }}
            body {{ background: #050c14; color: #e2e8f0; overflow: hidden; }}
            #radar-container {{
                position: relative; width: 100%; height: 580px;
                background: radial-gradient(circle at 50% 50%, #0d1e30 0%, #050c14 100%);
                border: 1px solid {container_border}; border-radius: 12px;
                box-shadow: {container_shadow};
            }}
            canvas {{ width: 100%; height: 100%; display: block; cursor: crosshair; }}

            .controls-panel {{
                position: absolute; bottom: 16px; left: 16px; right: 16px;
                background: rgba(10, 25, 41, 0.88); backdrop-filter: blur(8px);
                border: 1px solid #00e5ff44; border-radius: 8px; padding: 12px 18px;
                display: flex; align-items: center; justify-content: space-between; gap: 16px; z-index: 10;
            }}
            .btn {{
                background: #00e5ff; color: #050c14; border: none; padding: 8px 18px;
                font-weight: 700; border-radius: 6px; cursor: pointer; transition: all 0.2s;
                font-size: 13px; text-transform: uppercase; letter-spacing: 0.5px;
            }}
            .btn:hover {{ background: #38bdf8; box-shadow: 0 0 12px #00e5ff88; transform: translateY(-1px); }}
            .btn-secondary {{ background: #1e293b; color: #cbd5e1; border: 1px solid #475569; }}
            .btn-secondary:hover {{ background: #334155; color: white; }}

            .slider-group {{ flex-grow: 1; display: flex; align-items: center; gap: 12px; }}
            .slider-group input[type=range] {{ flex-grow: 1; accent-color: #00e5ff; cursor: pointer; }}

            .hud-panel {{
                position: absolute; top: 16px; left: 16px;
                background: rgba(10, 25, 41, 0.86); backdrop-filter: blur(6px);
                border: 1px solid #1e40af; border-left: 4px solid #00e5ff;
                border-radius: 6px; padding: 10px 14px; font-size: 12px; pointer-events: none; z-index: 10;
                max-width: 58%;
            }}
            .hud-title {{ font-size: 11px; color: #94a3b8; letter-spacing: 1px; text-transform: uppercase; }}
            .hud-ticker {{ font-size: 13px; color: #00e5ff; font-weight: 600; margin-top: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}

            .stats-badge {{
                position: absolute; top: 16px; right: 16px;
                background: rgba(10, 25, 41, 0.86); backdrop-filter: blur(6px);
                border: 1px solid #334155; border-radius: 6px; padding: 10px 14px;
                font-size: 12px; text-align: right; pointer-events: none; z-index: 10;
            }}
            .weather-pill {{
                display: inline-block; margin-top: 4px; padding: 2px 8px; border-radius: 999px;
                font-size: 10px; font-weight: 700; letter-spacing: 0.5px;
                background: {pill_bg};
                color: {pill_color};
                border: 1px solid {pill_border};
            }}
            #nodeTooltip {{
                position: absolute; display: none; pointer-events: none; z-index: 20;
                background: rgba(5, 12, 22, 0.94); border: 1px solid #38bdf8;
                border-radius: 8px; padding: 8px 12px; font-size: 12px;
                box-shadow: 0 6px 20px rgba(0, 0, 0, 0.55); max-width: 280px;
            }}
        </style>
    </head>
    <body>
        <div id="radar-container">
            <canvas id="radarCanvas"></canvas>
            <div id="nodeTooltip"></div>

            <div class="hud-panel">
                <div class="hud-title">📡 PSTU Drone Command • Live Mission Telemetry</div>
                <div id="liveTicker" class="hud-ticker">Simulating fleet operations across Dumki...</div>
            </div>

            <div class="stats-badge">
                <div style="color: #94a3b8;">Simulated Time: <b id="timeDisplay" style="color: #00e5ff; font-size: 15px;">0.0 min</b></div>
                <div class="weather-pill">{weather_badge}</div>
            </div>

            <div class="controls-panel">
                <button id="playBtn" class="btn" onclick="togglePlay()">⏸ Pause</button>
                <button class="btn btn-secondary" onclick="resetSim()">↺ Reset</button>

                <div class="slider-group">
                    <span style="font-size: 12px; color: #94a3b8;">Timeline:</span>
                    <input id="timelineSlider" type="range" min="0" max="240" step="0.5" value="0" oninput="onSliderScrub(this.value)">
                </div>

                <div style="display: flex; align-items: center; gap: 8px;">
                    <span style="font-size: 12px; color: #94a3b8;">Speed:</span>
                    <button class="btn btn-secondary" style="padding: 4px 10px;" onclick="setSpeed(1)">1x</button>
                    <button class="btn btn-secondary" style="padding: 4px 10px;" onclick="setSpeed(3)">3x</button>
                    <button class="btn btn-secondary" style="padding: 4px 10px;" onclick="setSpeed(8)">8x</button>
                </div>
            </div>
        </div>

        <script>
            const canvas = document.getElementById('radarCanvas');
            const ctx = canvas.getContext('2d');
            const tooltipEl = document.getElementById('nodeTooltip');

            const rawNodes = {nodes_json};
            const rawEvents = {events_json};
            const fleetIds = {fleet_json};
            const reqCategories = {req_cat_json};
            const floodMode = {flood_js};
            const heatwaveMode = {heat_js};
            const ambientTempC = {temp_c};

            let isPlaying = true;
            let simTime = 0.0;
            let prevSimTime = 0.0;
            let playbackSpeed = 2.0;
            let maxSimTime = 240.0;
            let lastTimestamp = 0;
            let rotorAngle = 0;
            let frameTick = 0;
            let hoveredNodeId = null;
            let mousePos = {{ x: -999, y: -999 }};

            // Raindrop particles for Flood mode
            const raindrops = Array.from({{ length: 150 }}, () => ({{
                x: Math.random() * 1400,
                y: Math.random() * 600,
                len: 10 + Math.random() * 14,
                speed: 7 + Math.random() * 7,
                alpha: 0.16 + Math.random() * 0.28,
            }}));

            // Rising heat shimmer particles for Extreme Heatwave mode
            const heatParticles = Array.from({{ length: 115 }}, () => ({{
                x: Math.random() * 1400,
                y: Math.random() * 600,
                vy: 0.9 + Math.random() * 1.9,
                size: 1.5 + Math.random() * 2.8,
                wobble: Math.random() * Math.PI * 2,
                alpha: 0.20 + Math.random() * 0.42,
                isHotRed: Math.random() > 0.65,
            }}));

            // Flood water low-lying basin polygons (normalized relative coordinates around Dumki rivers/plains)
            const waterPockets = [
                {{ rx: 0.20, ry: 0.28, r: 95 }},
                {{ rx: 0.78, ry: 0.24, r: 82 }},
                {{ rx: 0.30, ry: 0.72, r: 108 }},
                {{ rx: 0.68, ry: 0.74, r: 112 }},
            ];

            // Pre-index event category by parsing REQ-xxx from event details
            const eventCategoryMap = rawEvents.map(ev => {{
                const m = ev.details ? ev.details.match(/REQ-\\d+/) : null;
                if (m && reqCategories[m[0]]) return reqCategories[m[0]];
                return 'general';
            }});

            function resize() {{
                canvas.width = canvas.parentElement.clientWidth;
                canvas.height = canvas.parentElement.clientHeight;
            }}
            window.addEventListener('resize', resize);
            resize();

            const allLats = [rawNodes.depot.lat, ...rawNodes.delivery_nodes.map(n => n.lat)];
            const allLons = [rawNodes.depot.lon, ...rawNodes.delivery_nodes.map(n => n.lon)];
            const minLat = Math.min(...allLats) - 0.006;
            const maxLat = Math.max(...allLats) + 0.006;
            const minLon = Math.min(...allLons) - 0.008;
            const maxLon = Math.max(...allLons) + 0.008;

            function project(lat, lon) {{
                const padX = 72;
                const padTop = 78;
                const padBottom = 94;
                const w = canvas.width - padX * 2;
                const h = canvas.height - padTop - padBottom;
                const x = padX + ((lon - minLon) / (maxLon - minLon)) * w;
                const y = (canvas.height - padBottom) - ((lat - minLat) / (maxLat - minLat)) * h;
                return {{ x, y }};
            }}

            function getNodePositions() {{
                const depotPos = project(rawNodes.depot.lat, rawNodes.depot.lon);
                const map = {{}};
                map[rawNodes.depot.id] = depotPos;
                rawNodes.delivery_nodes.forEach(n => {{
                    map[n.id] = project(n.lat, n.lon);
                }});
                return {{ depotPos, map }};
            }}

            // Compute non-overlapping label positions around the dense central campus cluster
            function computeDeclutteredLabels(depotPos, nodePosMap) {{
                const placed = [{{
                    x: depotPos.x - 75, y: depotPos.y - 42, w: 150, h: 20
                }}];
                const labelPos = {{}};

                // Sort nodes by distance from depot (inner campus nodes first so they fan out cleanly)
                const ordered = [...rawNodes.delivery_nodes].sort((a, b) => a.dist_km - b.dist_km);
                ordered.forEach((n, idx) => {{
                    const p = nodePosMap[n.id];
                    const dx = p.x - depotPos.x;
                    const dy = p.y - depotPos.y;
                    const distPx = Math.hypot(dx, dy);
                    const angle = Math.atan2(dy, dx);
                    const isClustered = distPx < 95;

                    let lx = p.x;
                    let ly = p.y + (dy >= 0 ? 22 : -18);
                    if (isClustered) {{
                        const push = 62 + (idx % 2) * 18;
                        lx = depotPos.x + Math.cos(angle) * (distPx + push);
                        ly = depotPos.y + Math.sin(angle) * (distPx + push);
                    }}

                    ctx.font = n.zone.includes('PSTU') ? 'bold 11px sans-serif' : '10.5px sans-serif';
                    const textW = ctx.measureText(n.short_name).width + 12;
                    const textH = 17;

                    // Clamp inside visible canvas area
                    lx = Math.max(textW / 2 + 12, Math.min(canvas.width - textW / 2 - 12, lx));
                    ly = Math.max(78, Math.min(canvas.height - 98, ly));

                    // Iterative collision avoidance against previously placed labels
                    for (let attempt = 0; attempt < 16; attempt++) {{
                        const box = {{ x: lx - textW / 2, y: ly - textH / 2, w: textW, h: textH }};
                        const collides = placed.some(b =>
                            !(box.x + box.w + 4 < b.x || box.x > b.x + b.w + 4 || box.y + box.h + 3 < b.y || box.y > b.y + b.h + 3)
                        );
                        if (!collides) break;
                        const sign = (attempt % 2 === 0 ? 1 : -1);
                        ly += sign * (12 + Math.floor(attempt / 2) * 6);
                        lx += Math.cos(angle) * 10;
                        lx = Math.max(textW / 2 + 12, Math.min(canvas.width - textW / 2 - 12, lx));
                        ly = Math.max(78, Math.min(canvas.height - 98, ly));
                    }}

                    placed.push({{ x: lx - textW / 2, y: ly - textH / 2, w: textW, h: textH }});
                    labelPos[n.id] = {{ x: lx, y: ly, leader: isClustered || Math.hypot(lx - p.x, ly - p.y) > 26 }};
                }});
                return labelPos;
            }}

            class DroneActor {{
                constructor(id, index) {{
                    const {{ depotPos }} = getNodePositions();
                    this.id = id;
                    this.index = index;
                    this.x = depotPos.x + (index % 2 === 0 ? -18 : 18);
                    this.y = depotPos.y + (Math.floor(index / 2) * 18 - 9);
                    this.status = 'IDLE';
                    this.soc = 1.0;
                    this.targetX = this.x;
                    this.targetY = this.y;
                    this.activeCategory = 'general';
                    this.trail = [];
                }}

                update(t, depotPos, nodePosMap, jumped) {{
                    if (jumped) this.trail = [];
                    let currentEvent = null;
                    let currentCat = 'general';
                    for (let i = 0; i < rawEvents.length; i++) {{
                        const ev = rawEvents[i];
                        if (ev.drone_id === this.id && ev.simulation_time_min <= t) {{
                            currentEvent = ev;
                            currentCat = eventCategoryMap[i];
                        }}
                    }}

                    const homeX = depotPos.x + (this.index % 2 === 0 ? -22 : 22);
                    const homeY = depotPos.y + (Math.floor(this.index / 2) * 20 - 10);

                    if (currentEvent) {{
                        this.soc = currentEvent.soc ?? 1.0;
                        if (currentEvent.event_type === 'MISSION_DISPATCH') {{
                            this.status = 'OUTBOUND';
                            this.activeCategory = currentCat;
                            for (let n of rawNodes.delivery_nodes) {{
                                if (currentEvent.details.includes(n.id)) {{
                                    this.targetX = nodePosMap[n.id].x;
                                    this.targetY = nodePosMap[n.id].y;
                                }}
                            }}
                        }} else if (currentEvent.event_type === 'PACKAGE_DELIVERED') {{
                            this.status = 'RETURNING';
                            this.targetX = homeX;
                            this.targetY = homeY;
                        }} else if (currentEvent.event_type === 'CHARGING_STARTED') {{
                            this.status = 'CHARGING';
                            this.targetX = homeX;
                            this.targetY = homeY;
                        }} else if (currentEvent.event_type === 'CHARGING_QUEUE_ENTER') {{
                            this.status = 'QUEUED';
                            this.targetX = homeX;
                            this.targetY = homeY;
                        }} else if (currentEvent.event_type === 'DRONE_AVAILABLE' || currentEvent.event_type === 'RETURNED_TO_DEPOT') {{
                            this.status = 'IDLE';
                            this.activeCategory = 'general';
                            this.targetX = homeX;
                            this.targetY = homeY;
                        }}
                    }} else {{
                        this.status = 'IDLE';
                        this.soc = 1.0;
                        this.targetX = homeX;
                        this.targetY = homeY;
                    }}

                    if (this.status === 'OUTBOUND' || this.status === 'RETURNING') {{
                        const speedFactor = jumped ? 0.55 : 0.06;
                        this.x += (this.targetX - this.x) * speedFactor;
                        this.y += (this.targetY - this.y) * speedFactor;
                    }} else {{
                        this.x += (homeX - this.x) * 0.14;
                        this.y += (homeY - this.y) * 0.14;
                    }}

                    this.trail.push({{ x: this.x, y: this.y }});
                    if (this.trail.length > 24) this.trail.shift();
                }}

                draw() {{
                    // 1. Multi-segment Luminous Motion Trail Glow
                    if (this.trail.length > 2 && (this.status === 'OUTBOUND' || this.status === 'RETURNING')) {{
                        const isMed = floodMode && this.status === 'OUTBOUND' && this.activeCategory === 'medicine';
                        const glowHex = isMed ? '#ef4444' : (this.status === 'OUTBOUND' ? '#00e5ff' : '#a855f7');
                        const rgb = isMed ? '239, 68, 68' : (this.status === 'OUTBOUND' ? '0, 229, 255' : '168, 85, 247');

                        ctx.save();
                        ctx.shadowBlur = 16;
                        ctx.shadowColor = glowHex;
                        ctx.lineCap = 'round';
                        for (let i = 1; i < this.trail.length; i++) {{
                            const frac = i / this.trail.length;
                            ctx.beginPath();
                            ctx.moveTo(this.trail[i - 1].x, this.trail[i - 1].y);
                            ctx.lineTo(this.trail[i].x, this.trail[i].y);
                            ctx.strokeStyle = `rgba(${{rgb}}, ${{(frac * 0.85).toFixed(2)}})`;
                            ctx.lineWidth = 1.2 + frac * 4.2;
                            ctx.stroke();
                        }}
                        // Crisp bright inner core
                        ctx.shadowBlur = 0;
                        ctx.beginPath();
                        ctx.moveTo(this.trail[Math.max(0, this.trail.length - 8)].x, this.trail[Math.max(0, this.trail.length - 8)].y);
                        for (let i = Math.max(1, this.trail.length - 8); i < this.trail.length; i++) {{
                            ctx.lineTo(this.trail[i].x, this.trail[i].y);
                        }}
                        ctx.strokeStyle = 'rgba(255, 255, 255, 0.72)';
                        ctx.lineWidth = 1.3;
                        ctx.stroke();
                        ctx.restore();
                    }}

                    ctx.save();
                    ctx.translate(this.x, this.y);

                    // Quadcopter Fuselage
                    ctx.fillStyle = '#0f172a';
                    ctx.strokeStyle = (floodMode && this.activeCategory === 'medicine' && this.status === 'OUTBOUND') ? '#f87171' : '#00e5ff';
                    ctx.lineWidth = 1.6;
                    ctx.beginPath();
                    ctx.arc(0, 0, 7, 0, Math.PI * 2);
                    ctx.fill();
                    ctx.stroke();

                    // 4 Arm Struts
                    const armLen = 11;
                    ctx.strokeStyle = '#64748b';
                    ctx.lineWidth = 2;
                    ctx.beginPath();
                    ctx.moveTo(-armLen, -armLen); ctx.lineTo(armLen, armLen);
                    ctx.moveTo(-armLen, armLen); ctx.lineTo(armLen, -armLen);
                    ctx.stroke();

                    // Spinning Propeller Rotors
                    const bladeColor = this.status === 'CHARGING' ? '#22c55e' : (this.status === 'IDLE' ? '#94a3b8' : '#00e5ff');
                    const bladeSpeed = (this.status === 'IDLE' || this.status === 'CHARGING') ? 0.05 : 0.4;
                    const rAngle = rotorAngle * bladeSpeed;

                    [[-armLen, -armLen], [armLen, armLen], [-armLen, armLen], [armLen, -armLen]].forEach(([rx, ry]) => {{
                        ctx.save();
                        ctx.translate(rx, ry);
                        ctx.rotate(rAngle);
                        ctx.strokeStyle = bladeColor;
                        ctx.lineWidth = 2;
                        ctx.beginPath();
                        ctx.moveTo(-5, 0); ctx.lineTo(5, 0);
                        ctx.stroke();
                        ctx.restore();
                    }});

                    // Battery HUD Tag + Rapid-Drain Visual Bar (Heat Warning)
                    const socPct = Math.round(this.soc * 100);
                    const inFlight = this.status === 'OUTBOUND' || this.status === 'RETURNING';
                    const thermalFlash = heatwaveMode && inFlight && (Math.floor(frameTick / 10) % 2 === 0);

                    let socColor = socPct > 50 ? '#22c55e' : (socPct > 25 ? '#eab308' : '#ef4444');
                    let badgeBorder = socColor;
                    if (heatwaveMode) {{
                        if (socPct <= 45) {{
                            socColor = '#ef4444';
                            badgeBorder = thermalFlash ? '#fca5a5' : '#ef4444';
                        }} else if (socPct <= 75 || inFlight) {{
                            socColor = thermalFlash ? '#ef4444' : '#f97316';
                            badgeBorder = '#f97316';
                        }}
                    }}

                    ctx.fillStyle = (heatwaveMode && inFlight) ? 'rgba(38, 12, 8, 0.90)' : 'rgba(5, 12, 20, 0.88)';
                    ctx.strokeStyle = badgeBorder;
                    ctx.lineWidth = (heatwaveMode && inFlight) ? 1.4 : 1;
                    ctx.beginPath();
                    ctx.roundRect(-26, -31, 52, 18, 3);
                    ctx.fill();
                    ctx.stroke();

                    ctx.font = 'bold 8px monospace';
                    ctx.fillStyle = (heatwaveMode && socPct <= 60) ? '#fecaca' : '#f8fafc';
                    ctx.textAlign = 'center';
                    let statusIcon = this.status === 'CHARGING'
                        ? '⚡'
                        : (this.status === 'OUTBOUND'
                            ? (this.activeCategory === 'medicine' ? '💊' : (heatwaveMode ? '🔥' : '📦'))
                            : (heatwaveMode && inFlight ? '⚠' : '🔋'));
                    ctx.fillText(`${{statusIcon}} ${{socPct}}%`, 0, -21);

                    // Segmented Battery Level Bar inside HUD tag
                    const barW = 42;
                    const fillW = Math.max(2, Math.round(barW * Math.max(0, Math.min(1, this.soc))));
                    ctx.fillStyle = 'rgba(15, 23, 42, 0.95)';
                    ctx.fillRect(-21, -18, barW, 3.5);
                    ctx.fillStyle = socColor;
                    ctx.fillRect(-21, -18, fillW, 3.5);

                    ctx.font = 'bold 9px sans-serif';
                    ctx.fillStyle = heatwaveMode ? '#fdba74' : '#38bdf8';
                    ctx.fillText(this.id, 0, 22);

                    ctx.restore();
                }}
            }}

            const drones = fleetIds.map((id, idx) => new DroneActor(id, idx));

            function getActiveMedicineTargetNodes(t) {{
                // Identify nodes with pending/in-transit medicine orders at simulation time t
                const medNodes = new Set();
                const dispatchedReqs = new Set();
                const deliveredReqs = new Set();
                for (let i = 0; i < rawEvents.length; i++) {{
                    const ev = rawEvents[i];
                    if (ev.simulation_time_min > t) break;
                    const reqMatch = ev.details ? ev.details.match(/REQ-\\d+/) : null;
                    const reqId = reqMatch ? reqMatch[0] : null;
                    if (ev.event_type === 'ORDER_ARRIVED' && reqId && eventCategoryMap[i] === 'medicine') {{
                        for (let n of rawNodes.delivery_nodes) {{
                            if (ev.details.includes(n.id)) medNodes.add(n.id);
                        }}
                    }}
                    if (ev.event_type === 'MISSION_DISPATCH' && reqId && eventCategoryMap[i] === 'medicine') {{
                        dispatchedReqs.add(reqId);
                        for (let n of rawNodes.delivery_nodes) {{
                            if (ev.details.includes(n.id)) medNodes.add(n.id);
                        }}
                    }}
                    if (ev.event_type === 'PACKAGE_DELIVERED' && reqId) {{
                        deliveredReqs.add(reqId);
                    }}
                }}
                // Keep pulsing any node with an active or recently dispatched medicine order
                const activeTargets = new Set();
                for (let i = 0; i < rawEvents.length; i++) {{
                    const ev = rawEvents[i];
                    if (ev.simulation_time_min > t) break;
                    if ((ev.event_type === 'ORDER_ARRIVED' || ev.event_type === 'MISSION_DISPATCH') && eventCategoryMap[i] === 'medicine') {{
                        const m = ev.details ? ev.details.match(/REQ-\\d+/) : null;
                        if (m && !deliveredReqs.has(m[0])) {{
                            for (let n of rawNodes.delivery_nodes) {{
                                if (ev.details.includes(n.id)) activeTargets.add(n.id);
                            }}
                        }}
                    }}
                }}
                return activeTargets;
            }}

            function getRecentDeliveryPulses(t) {{
                // Trigger expanding delivery shockwaves for events within [t - 3.5, t]
                const pulses = [];
                for (let i = 0; i < rawEvents.length; i++) {{
                    const ev = rawEvents[i];
                    if (ev.event_type === 'PACKAGE_DELIVERED' && ev.simulation_time_min <= t && (t - ev.simulation_time_min) <= 3.5) {{
                        for (let n of rawNodes.delivery_nodes) {{
                            if (ev.details.includes(n.id)) {{
                                const progress = (t - ev.simulation_time_min) / 3.5;
                                pulses.push({{ nodeId: n.id, progress, isMedicine: eventCategoryMap[i] === 'medicine' }});
                            }}
                        }}
                    }}
                }}
                return pulses;
            }}

            function drawFloodEnvironment() {{
                if (!floodMode) return;

                // Blue water wash over low-lying areas + animated ripple contours
                ctx.save();
                const floodGrad = ctx.createRadialGradient(
                    canvas.width * 0.5, canvas.height * 0.55, 60,
                    canvas.width * 0.5, canvas.height * 0.55, canvas.width * 0.68
                );
                floodGrad.addColorStop(0, 'rgba(14, 116, 144, 0.16)');
                floodGrad.addColorStop(1, 'rgba(2, 132, 199, 0.30)');
                ctx.fillStyle = floodGrad;
                ctx.fillRect(0, 0, canvas.width, canvas.height);

                waterPockets.forEach((wp, idx) => {{
                    const cx = wp.rx * canvas.width;
                    const cy = wp.ry * canvas.height;
                    const wave = Math.sin(frameTick * 0.04 + idx) * 6;
                    const g = ctx.createRadialGradient(cx, cy, 8, cx, cy, wp.r + wave);
                    g.addColorStop(0, 'rgba(56, 189, 248, 0.22)');
                    g.addColorStop(0.65, 'rgba(2, 132, 199, 0.12)');
                    g.addColorStop(1, 'rgba(2, 132, 199, 0.0)');
                    ctx.fillStyle = g;
                    ctx.beginPath();
                    ctx.arc(cx, cy, wp.r + wave, 0, Math.PI * 2);
                    ctx.fill();
                }});

                // Diagonal wind-driven monsoon rain streaks
                ctx.lineWidth = 1.1;
                raindrops.forEach(drop => {{
                    drop.x -= drop.speed * 0.45;
                    drop.y += drop.speed;
                    if (drop.y > canvas.height) {{ drop.y = -20; drop.x = Math.random() * (canvas.width + 180); }}
                    if (drop.x < -30) {{ drop.x = canvas.width + 20; }}

                    ctx.strokeStyle = `rgba(125, 211, 252, ${{drop.alpha}})`;
                    ctx.beginPath();
                    ctx.moveTo(drop.x, drop.y);
                    ctx.lineTo(drop.x - drop.len * 0.45, drop.y + drop.len);
                    ctx.stroke();
                }});
                ctx.restore();
            }}

            function drawHeatwaveEnvironment() {{
                if (!heatwaveMode) return;

                ctx.save();
                const pulse = 0.5 + 0.5 * Math.sin(frameTick * 0.05);

                // 1. Orange / Red Heat Vignette Glow around radar edges
                const vignette = ctx.createRadialGradient(
                    canvas.width * 0.5, canvas.height * 0.52, canvas.height * 0.18,
                    canvas.width * 0.5, canvas.height * 0.52, canvas.width * 0.68
                );
                vignette.addColorStop(0, 'rgba(251, 146, 60, 0.05)');
                vignette.addColorStop(0.55, `rgba(234, 88, 12, ${{(0.14 + pulse * 0.06).toFixed(3)}})`);
                vignette.addColorStop(1, `rgba(220, 38, 38, ${{(0.34 + pulse * 0.10).toFixed(3)}})`);
                ctx.fillStyle = vignette;
                ctx.fillRect(0, 0, canvas.width, canvas.height);

                // 2. Subtle Wavy Thermal Shimmer Ribbons rising across the map
                for (let row = 0; row < 5; row++) {{
                    const baseY = ((canvas.height - ((frameTick * 0.8 + row * 115) % (canvas.height + 60))) + 30);
                    ctx.beginPath();
                    for (let x = 0; x <= canvas.width; x += 24) {{
                        const wy = baseY + Math.sin(x * 0.025 + frameTick * 0.07 + row) * 6;
                        if (x === 0) ctx.moveTo(x, wy);
                        else ctx.lineTo(x, wy);
                    }}
                    ctx.strokeStyle = 'rgba(251, 146, 60, 0.09)';
                    ctx.lineWidth = 2.0;
                    ctx.stroke();
                }}

                // 3. Rising Heat Shimmer Particles
                heatParticles.forEach(p => {{
                    p.y -= p.vy;
                    p.x += Math.sin(frameTick * 0.07 + p.wobble) * 0.75;
                    if (p.y < -15) {{
                        p.y = canvas.height + 10;
                        p.x = Math.random() * canvas.width;
                    }}
                    ctx.fillStyle = p.isHotRed
                        ? `rgba(239, 68, 68, ${{p.alpha}})`
                        : `rgba(251, 191, 36, ${{p.alpha}})`;
                    ctx.shadowBlur = 8;
                    ctx.shadowColor = p.isHotRed ? '#ef4444' : '#f97316';
                    ctx.beginPath();
                    ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
                    ctx.fill();
                }});
                ctx.shadowBlur = 0;

                // 4. Big Animated Sun Icon + 39°C Temperature HUD (top-right under stats badge)
                const sunX = canvas.width - 74;
                const sunY = 122;
                const coronaR = 26 + pulse * 6;

                const sunGlow = ctx.createRadialGradient(sunX, sunY, 6, sunX, sunY, coronaR + 18);
                sunGlow.addColorStop(0, 'rgba(254, 240, 138, 0.85)');
                sunGlow.addColorStop(0.45, 'rgba(249, 115, 22, 0.45)');
                sunGlow.addColorStop(1, 'rgba(220, 38, 38, 0.0)');
                ctx.fillStyle = sunGlow;
                ctx.beginPath();
                ctx.arc(sunX, sunY, coronaR + 18, 0, Math.PI * 2);
                ctx.fill();

                // Rotating Sun Rays
                ctx.save();
                ctx.translate(sunX, sunY);
                ctx.rotate(frameTick * 0.008);
                ctx.strokeStyle = '#fb923c';
                ctx.lineWidth = 2.4;
                for (let r = 0; r < 12; r++) {{
                    const ang = (r / 12) * Math.PI * 2;
                    ctx.beginPath();
                    ctx.moveTo(Math.cos(ang) * 21, Math.sin(ang) * 21);
                    ctx.lineTo(Math.cos(ang) * 31, Math.sin(ang) * 31);
                    ctx.stroke();
                }}
                ctx.restore();

                // Sun Core Disc
                const discGrad = ctx.createRadialGradient(sunX - 4, sunY - 4, 2, sunX, sunY, 18);
                discGrad.addColorStop(0, '#fef9c3');
                discGrad.addColorStop(0.6, '#f97316');
                discGrad.addColorStop(1, '#dc2626');
                ctx.fillStyle = discGrad;
                ctx.beginPath();
                ctx.arc(sunX, sunY, 17, 0, Math.PI * 2);
                ctx.fill();

                // Temperature Badge Pill beneath Sun
                ctx.fillStyle = 'rgba(30, 10, 6, 0.88)';
                ctx.strokeStyle = '#f97316';
                ctx.lineWidth = 1.4;
                ctx.beginPath();
                ctx.roundRect(sunX - 40, sunY + 34, 80, 22, 6);
                ctx.fill();
                ctx.stroke();

                ctx.font = 'bold 12px sans-serif';
                ctx.fillStyle = '#fed7aa';
                ctx.textAlign = 'center';
                ctx.fillText(`🔥 ${{ambientTempC}}°C`, sunX, sunY + 49);

                ctx.restore();
            }}

            function updateHoverTooltip(depotPos, nodePosMap) {{
                let found = null;
                const dDepot = Math.hypot(mousePos.x - depotPos.x, mousePos.y - depotPos.y);
                if (dDepot <= 24) {{
                    found = {{
                        id: rawNodes.depot.id,
                        title: rawNodes.depot.name,
                        sub: `Central Command Hub • ${{rawNodes.depot.id}}`,
                        meta: 'Primary Battery & Charging Dock',
                        x: depotPos.x,
                        y: depotPos.y,
                    }};
                }} else {{
                    let bestDist = 20;
                    for (const n of rawNodes.delivery_nodes) {{
                        const p = nodePosMap[n.id];
                        const dist = Math.hypot(mousePos.x - p.x, mousePos.y - p.y);
                        if (dist < bestDist) {{
                            bestDist = dist;
                            found = {{
                                id: n.id,
                                title: n.name,
                                sub: `${{n.zone}} • ${{n.id}}`,
                                meta: `Corridor Distance: ${{n.dist_km}} km`,
                                x: p.x,
                                y: p.y,
                            }};
                        }}
                    }}
                }}

                if (found) {{
                    hoveredNodeId = found.id;
                    tooltipEl.style.display = 'block';
                    tooltipEl.innerHTML = `
                        <div style="font-weight:700; color:#f8fafc; margin-bottom:2px;">${{found.title}}</div>
                        <div style="font-size:11px; color:#38bdf8;">${{found.sub}}</div>
                        <div style="font-size:11px; color:#94a3b8; margin-top:2px;">${{found.meta}}</div>
                    `;
                    const left = Math.min(canvas.width - 270, Math.max(12, found.x + 16));
                    const top = Math.max(70, found.y - 44);
                    tooltipEl.style.left = left + 'px';
                    tooltipEl.style.top = top + 'px';
                }} else {{
                    hoveredNodeId = null;
                    tooltipEl.style.display = 'none';
                }}
            }}

            function drawRadar(jumped) {{
                ctx.clearRect(0, 0, canvas.width, canvas.height);

                const {{ depotPos, map: nodePosMap }} = getNodePositions();
                const labelPos = computeDeclutteredLabels(depotPos, nodePosMap);
                const medPulseNodes = floodMode ? getActiveMedicineTargetNodes(simTime) : new Set();
                const deliveryPulses = getRecentDeliveryPulses(simTime);

                // 1. Tactical Range Rings
                ctx.strokeStyle = floodMode
                    ? 'rgba(56, 189, 248, 0.08)'
                    : (heatwaveMode ? 'rgba(249, 115, 22, 0.09)' : 'rgba(0, 229, 255, 0.05)');
                ctx.lineWidth = 1;
                for (let r = 80; r < canvas.width; r += 80) {{
                    ctx.beginPath();
                    ctx.arc(depotPos.x, depotPos.y, r, 0, Math.PI * 2);
                    ctx.stroke();
                }}

                // 2. Environmental FX (Flood Water+Rain OR Extreme Heatwave Vignette+Shimmer+Sun)
                drawFloodEnvironment();
                drawHeatwaveEnvironment();

                // 3. Air Corridors
                rawNodes.delivery_nodes.forEach(n => {{
                    const p = nodePosMap[n.id];
                    ctx.strokeStyle = n.zone.includes('PSTU') ? 'rgba(56, 189, 248, 0.28)' : 'rgba(245, 158, 11, 0.20)';
                    ctx.lineWidth = n.zone.includes('PSTU') ? 2 : 1.5;
                    ctx.setLineDash([4, 6]);
                    ctx.beginPath();
                    ctx.moveTo(depotPos.x, depotPos.y);
                    ctx.lineTo(p.x, p.y);
                    ctx.stroke();
                    ctx.setLineDash([]);
                }});

                // 4. Delivery Shockwave Pulses
                deliveryPulses.forEach(dp => {{
                    const p = nodePosMap[dp.nodeId];
                    const r1 = 10 + dp.progress * 38;
                    const r2 = 6 + dp.progress * 24;
                    const alpha = Math.max(0, 1 - dp.progress);
                    const rgb = dp.isMedicine ? '239, 68, 68' : '34, 211, 238';
                    ctx.save();
                    ctx.strokeStyle = `rgba(${{rgb}}, ${{(alpha * 0.9).toFixed(2)}})`;
                    ctx.lineWidth = 2.4;
                    ctx.beginPath();
                    ctx.arc(p.x, p.y, r1, 0, Math.PI * 2);
                    ctx.stroke();

                    ctx.strokeStyle = `rgba(34, 197, 94, ${{(alpha * 0.75).toFixed(2)}})`;
                    ctx.lineWidth = 1.6;
                    ctx.beginPath();
                    ctx.arc(p.x, p.y, r2, 0, Math.PI * 2);
                    ctx.stroke();
                    ctx.restore();
                }});

                // 5. Delivery Nodes + Medicine Priority Red Pulse + Decluttered Labels
                const pulsePhase = (frameTick % 48) / 48;
                rawNodes.delivery_nodes.forEach(n => {{
                    const p = nodePosMap[n.id];
                    const isCampus = n.zone.includes('PSTU');
                    const isHovered = hoveredNodeId === n.id;
                    const hasMedPulse = medPulseNodes.has(n.id);

                    // Medicine emergency red pulse in Flood mode
                    if (hasMedPulse) {{
                        const mr = 10 + pulsePhase * 24;
                        const ma = (1 - pulsePhase) * 0.85;
                        ctx.save();
                        ctx.strokeStyle = `rgba(239, 68, 68, ${{ma.toFixed(2)}})`;
                        ctx.lineWidth = 2.5;
                        ctx.beginPath();
                        ctx.arc(p.x, p.y, mr, 0, Math.PI * 2);
                        ctx.stroke();

                        ctx.fillStyle = 'rgba(239, 68, 68, 0.25)';
                        ctx.beginPath();
                        ctx.arc(p.x, p.y, 14, 0, Math.PI * 2);
                        ctx.fill();
                        ctx.restore();
                    }}

                    // Node Aura
                    ctx.fillStyle = isHovered
                        ? 'rgba(56, 189, 248, 0.35)'
                        : (isCampus ? 'rgba(56, 189, 248, 0.16)' : 'rgba(245, 158, 11, 0.14)');
                    ctx.beginPath();
                    ctx.arc(p.x, p.y, isHovered ? 18 : 13, 0, Math.PI * 2);
                    ctx.fill();

                    // Node Core
                    ctx.fillStyle = hasMedPulse ? '#ef4444' : (isCampus ? '#0284c7' : '#d97706');
                    ctx.beginPath();
                    ctx.arc(p.x, p.y, isHovered ? 7.5 : 6, 0, Math.PI * 2);
                    ctx.fill();
                    if (isHovered || hasMedPulse) {{
                        ctx.strokeStyle = hasMedPulse ? '#fca5a5' : '#e0f2fe';
                        ctx.lineWidth = 1.6;
                        ctx.stroke();
                    }}

                    // Leader line + pill label (decluttered)
                    const lp = labelPos[n.id];
                    if (lp.leader) {{
                        ctx.save();
                        ctx.strokeStyle = 'rgba(148, 163, 184, 0.45)';
                        ctx.lineWidth = 1;
                        ctx.beginPath();
                        ctx.moveTo(p.x, p.y);
                        ctx.lineTo(lp.x, lp.y);
                        ctx.stroke();
                        ctx.restore();
                    }}

                    const labelText = hasMedPulse ? `💊 ${{n.short_name}}` : n.short_name;
                    ctx.font = isCampus ? 'bold 10.5px sans-serif' : '10px sans-serif';
                    const tw = ctx.measureText(labelText).width + 10;
                    ctx.fillStyle = isHovered ? 'rgba(2, 132, 199, 0.85)' : 'rgba(5, 12, 20, 0.78)';
                    ctx.beginPath();
                    ctx.roundRect(lp.x - tw / 2, lp.y - 8, tw, 15, 4);
                    ctx.fill();

                    ctx.fillStyle = hasMedPulse ? '#fecaca' : (isCampus ? '#e0f2fe' : '#cbd5e1');
                    ctx.textAlign = 'center';
                    ctx.fillText(labelText, lp.x, lp.y + 3);
                }});

                // 6. Central Hub (PSTU Campus Drone Depot)
                const hubHovered = hoveredNodeId === rawNodes.depot.id;
                ctx.fillStyle = hubHovered ? 'rgba(239, 68, 68, 0.30)' : 'rgba(239, 68, 68, 0.18)';
                ctx.beginPath();
                ctx.arc(depotPos.x, depotPos.y, hubHovered ? 30 : 26, 0, Math.PI * 2);
                ctx.fill();

                ctx.strokeStyle = '#ef4444';
                ctx.lineWidth = 2.2;
                ctx.beginPath();
                ctx.arc(depotPos.x, depotPos.y, 16, 0, Math.PI * 2);
                ctx.stroke();

                ctx.fillStyle = '#22c55e';
                ctx.beginPath();
                ctx.arc(depotPos.x - 7, depotPos.y, 3, 0, Math.PI * 2);
                ctx.arc(depotPos.x + 7, depotPos.y, 3, 0, Math.PI * 2);
                ctx.fill();

                ctx.font = 'bold 11.5px sans-serif';
                const hubLabel = '🚁 PSTU Central Hub';
                const htw = ctx.measureText(hubLabel).width + 12;
                ctx.fillStyle = 'rgba(5, 12, 20, 0.85)';
                ctx.beginPath();
                ctx.roundRect(depotPos.x - htw / 2, depotPos.y - 41, htw, 17, 4);
                ctx.fill();
                ctx.fillStyle = '#f87171';
                ctx.textAlign = 'center';
                ctx.fillText(hubLabel, depotPos.x, depotPos.y - 29);

                // 7. Update and Draw Drones
                drones.forEach(d => {{
                    d.update(simTime, depotPos, nodePosMap, jumped);
                    d.draw();
                }});

                updateHoverTooltip(depotPos, nodePosMap);
            }}

            canvas.addEventListener('mousemove', (e) => {{
                const rect = canvas.getBoundingClientRect();
                mousePos = {{ x: e.clientX - rect.left, y: e.clientY - rect.top }};
            }});
            canvas.addEventListener('mouseleave', () => {{
                mousePos = {{ x: -999, y: -999 }};
                hoveredNodeId = null;
                tooltipEl.style.display = 'none';
            }});

            function loop(timestamp) {{
                if (!lastTimestamp) lastTimestamp = timestamp;
                const dt = (timestamp - lastTimestamp) / 1000.0;
                lastTimestamp = timestamp;

                let jumped = false;
                if (isPlaying) {{
                    prevSimTime = simTime;
                    simTime += playbackSpeed * dt * 2.5;
                    if (simTime > maxSimTime) {{
                        simTime = 0.0;
                        jumped = true;
                    }}
                    document.getElementById('timelineSlider').value = simTime;
                    document.getElementById('timeDisplay').innerText = simTime.toFixed(1) + ' min';

                    const recentEvents = rawEvents.filter(e => e.simulation_time_min <= simTime && simTime - e.simulation_time_min < 5);
                    if (recentEvents.length > 0) {{
                        const latestEvent = recentEvents[recentEvents.length - 1];
                        document.getElementById('liveTicker').innerText = `[${{latestEvent.simulation_time_min.toFixed(1)}}m] ${{latestEvent.drone_id}}: ${{latestEvent.details}}`;
                    }}
                }}

                rotorAngle += 1;
                frameTick += 1;
                drawRadar(jumped);
                requestAnimationFrame(loop);
            }}
            requestAnimationFrame(loop);

            function togglePlay() {{
                isPlaying = !isPlaying;
                document.getElementById('playBtn').innerText = isPlaying ? '⏸ Pause' : '▶ Play Mission';
            }}

            function resetSim() {{
                simTime = 0.0;
                document.getElementById('timelineSlider').value = 0;
                document.getElementById('timeDisplay').innerText = '0.0 min';
                drawRadar(true);
            }}

            function onSliderScrub(val) {{
                const next = parseFloat(val);
                const jumped = Math.abs(next - simTime) > 2.5;
                simTime = next;
                document.getElementById('timeDisplay').innerText = simTime.toFixed(1) + ' min';
                drawRadar(jumped);
            }}

            function setSpeed(spd) {{
                playbackSpeed = spd;
            }}
        </script>
    </body>
    </html>
    """
    return html_code
