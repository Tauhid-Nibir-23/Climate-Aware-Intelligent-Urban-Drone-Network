"""
Sensitivity Analysis Runner (Part G)
Evaluates FCFSDispatcher vs. BatteryAwareDispatcher (BAPA) across variations in:
1. Fleet Size: 2 to 8 drones
2. Charging Bays: 1 to 4 bays
3. Arrival Rate: 2.0 to 12.0 orders/hour

Runs 10 paired random seeds per configuration under Extreme Heatwave (1.405x),
reports Mean ± 95% CI, runs paired significance tests, and saves:
- results/sensitivity_per_seed.csv
- results/sensitivity_summary.csv
- results/sensitivity_analysis.svg
- results/sensitivity_analysis.png (if rsvg-convert is available)
- results/SENSITIVITY_ANALYSIS.md
"""
from __future__ import annotations
import copy
import html
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any, Dict, List
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.algorithms import BatteryAwareDispatcher, FCFSDispatcher
from src.config import WEATHER_SCENARIOS, DroneSpecs
from src.generator import generate_synthetic_requests
from src.models import Drone
from src.network import DumkiNetwork
from src.simulation import DroneDeliverySimulation
from results.stats_utils import mean_and_ci95, paired_t_test, wilcoxon_signed_rank


SEEDS = [42, 101, 202, 303, 404, 505, 606, 707, 808, 909]

BASELINE_CFG = {
    "weather_key": "Extreme Monsoon / Heatwave",
    "fleet_size": 4,
    "charging_bays": 2,
    "arrival_rate_per_hour": 8.0,
    "num_requests": 35,
    "recharge_threshold_soc": 0.35,
    "max_duration_min": 480.0,
}

SWEEPS = [
    {
        "sweep_param": "fleet_size",
        "sweep_label": "Fleet Size (Drones)",
        "values": [2, 3, 4, 5, 6, 7, 8],
    },
    {
        "sweep_param": "charging_bays",
        "sweep_label": "Charging Bays (c)",
        "values": [1, 2, 3, 4],
    },
    {
        "sweep_param": "arrival_rate_per_hr",
        "sweep_label": "Arrival Rate (Orders/hr)",
        "values": [2.0, 4.0, 6.0, 8.0, 10.0, 12.0],
    },
]

METRICS_TO_SUMMARIZE = [
    "delivery_success_rate_pct",
    "mission_success_rate_pct",
    "failed_drones",
    "return_leg_failures",
    "reserve_violations",
    "avg_delivery_time_min",
    "total_charging_wait_min",
    "total_energy_consumed_wh",
    "drone_utilization_pct",
]


def _count_reserve_violations(events_log: List[Dict[str, Any]], min_reserve_soc: float = 0.20) -> int:
    violations = 0
    for ev in events_log:
        if ev["event_type"] in ("RETURNED_TO_DEPOT", "RETURN_FAILED", "MISSION_FAILED"):
            if ev["soc"] < min_reserve_soc - 1e-6:
                violations += 1
    return violations


def run_sensitivity_experiments() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Runs all OAT sensitivity sweeps with 10 paired seeds per configuration."""
    network = DumkiNetwork()
    specs = DroneSpecs()
    weather = WEATHER_SCENARIOS[BASELINE_CFG["weather_key"]]
    rows: List[Dict[str, Any]] = []

    for sweep in SWEEPS:
        param_name = sweep["sweep_param"]
        for val in sweep["values"]:
            fleet_size = int(val) if param_name == "fleet_size" else BASELINE_CFG["fleet_size"]
            charging_bays = int(val) if param_name == "charging_bays" else BASELINE_CFG["charging_bays"]
            arrival_rate = float(val) if param_name == "arrival_rate_per_hr" else BASELINE_CFG["arrival_rate_per_hour"]

            for seed in SEEDS:
                base_requests = generate_synthetic_requests(
                    network=network,
                    num_requests=BASELINE_CFG["num_requests"],
                    arrival_rate_per_hour=arrival_rate,
                    random_seed=seed,
                )

                for dispatcher_cls in (FCFSDispatcher, BatteryAwareDispatcher):
                    dispatcher = dispatcher_cls()
                    fleet = [Drone(drone_id=f"DRONE-{i+1:02d}", specs=specs) for i in range(fleet_size)]
                    sim = DroneDeliverySimulation(
                        network=network,
                        drones=fleet,
                        requests=copy.deepcopy(base_requests),
                        dispatcher=dispatcher,
                        weather=weather,
                        num_charging_bays=charging_bays,
                        recharge_threshold_soc=BASELINE_CFG["recharge_threshold_soc"],
                    )
                    sim.run(max_duration_min=BASELINE_CFG["max_duration_min"])
                    metrics = sim.get_summary_metrics()
                    reserve_violations = _count_reserve_violations(sim.events_log, specs.min_reserve_soc)

                    rows.append({
                        "sweep_param": param_name,
                        "sweep_label": sweep["sweep_label"],
                        "param_value": val,
                        "fleet_size": fleet_size,
                        "charging_bays": charging_bays,
                        "arrival_rate_per_hr": arrival_rate,
                        "weather_scenario": metrics["weather_scenario"],
                        "climate_multiplier": weather.climate_multiplier,
                        "seed": seed,
                        "algorithm": metrics["algorithm"],
                        "total_orders": metrics["total_orders"],
                        "delivered_orders": metrics["delivered_orders"],
                        "completed_missions": metrics["completed_missions"],
                        "failed_drones": metrics["failed_drones"],
                        "return_leg_failures": metrics["return_leg_failures"],
                        "reserve_violations": reserve_violations,
                        "delivery_success_rate_pct": metrics["success_rate_pct"],
                        "mission_success_rate_pct": metrics["mission_success_rate_pct"],
                        "avg_delivery_time_min": metrics["avg_delivery_time_min"],
                        "total_charging_wait_min": metrics["total_charging_wait_min"],
                        "total_energy_consumed_wh": metrics["total_energy_consumed_wh"],
                        "drone_utilization_pct": metrics["drone_utilization_pct"],
                    })

    df_seed = pd.DataFrame(rows)

    summary_rows: List[Dict[str, Any]] = []
    group_cols = ["sweep_param", "sweep_label", "param_value", "fleet_size", "charging_bays", "arrival_rate_per_hr", "algorithm"]
    for keys, grp in df_seed.groupby(group_cols, sort=False):
        row: Dict[str, Any] = dict(zip(group_cols, keys))
        row["n_seeds"] = len(grp)
        for col in METRICS_TO_SUMMARIZE:
            stats = mean_and_ci95(grp[col].tolist())
            row[f"{col}_mean"] = round(stats["mean"], 2)
            row[f"{col}_std"] = round(stats["std"], 2)
            row[f"{col}_ci95"] = round(stats["ci95"], 2)
            row[f"{col}_ci95_low"] = round(stats["ci95_low"], 2)
            row[f"{col}_ci95_high"] = round(stats["ci95_high"], 2)
        summary_rows.append(row)

    df_summary = pd.DataFrame(summary_rows)

    # Paired statistical tests per config
    stat_rows: List[Dict[str, Any]] = []
    cfg_cols = ["sweep_param", "sweep_label", "param_value"]
    for keys, grp in df_seed.groupby(cfg_cols, sort=False):
        fcfs_grp = grp[grp["algorithm"].str.contains("FCFS")].sort_values("seed")
        bapa_grp = grp[grp["algorithm"].str.contains("Battery-Aware")].sort_values("seed")
        for metric in ("mission_success_rate_pct", "avg_delivery_time_min", "total_charging_wait_min", "reserve_violations"):
            t_res = paired_t_test(fcfs_grp[metric].tolist(), bapa_grp[metric].tolist())
            w_res = wilcoxon_signed_rank(fcfs_grp[metric].tolist(), bapa_grp[metric].tolist())
            stat_rows.append({
                "sweep_param": keys[0],
                "sweep_label": keys[1],
                "param_value": keys[2],
                "metric": metric,
                "n_pairs": t_res["n"],
                "mean_diff_bapa_minus_fcfs": round(t_res["mean_diff"], 3),
                "t_stat": round(t_res["t_stat"], 3) if t_res["t_stat"] is not None else None,
                "t_p_value": t_res["p_value"],
                "wilcoxon_w": round(w_res["w_stat"], 2) if w_res["w_stat"] is not None else None,
                "wilcoxon_p_value": w_res["p_value"],
            })

    df_stats = pd.DataFrame(stat_rows)
    return df_seed, df_summary, df_stats


def _nice_bounds(values: List[float], floor_zero: bool = False, ceil_100: bool = False) -> tuple[float, float]:
    vmin = min(values)
    vmax = max(values)
    if math.isclose(vmin, vmax, abs_tol=1e-9):
        pad = 1.0 if math.isclose(vmin, 0.0, abs_tol=1e-9) else max(1.0, abs(vmin) * 0.1)
        lo, hi = vmin - pad, vmax + pad
    else:
        span = vmax - vmin
        lo, hi = vmin - 0.12 * span, vmax + 0.12 * span
    if floor_zero:
        lo = max(0.0, lo)
    if ceil_100:
        hi = min(102.0, max(hi, 100.5))
    return lo, hi


import math


def build_sensitivity_svg(df_summary: pd.DataFrame) -> str:
    """
    Renders a clean 3x2 multi-panel SVG chart comparing FCFS vs. BAPA with ±95% CI bars
    across Fleet Size (2-8), Charging Bays (1-4), and Arrival Rate (2-12/hr).
    """
    width, height = 1440, 860
    fcfs_color = "#dc2626"
    bapa_color = "#0d9488"
    bg_color = "#ffffff"
    panel_bg = "#f8fafc"
    grid_color = "#e2e8f0"
    axis_color = "#475569"
    text_color = "#0f172a"
    subtext_color = "#475569"

    panels_metrics = [
        ("mission_success_rate_pct", "Mission Success Rate (%)", True, True),
        ("avg_delivery_time_min", "Avg Delivery Time (min)", True, False),
    ]

    margin_left = 72
    margin_top = 114
    col_gap = 48
    row_gap = 78
    panel_w = 408
    panel_h = 272

    svg_parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="{bg_color}"/>',
        f'<text x="{width/2}" y="36" text-anchor="middle" font-family="DejaVu Sans, Liberation Sans, Arial, sans-serif" font-size="22" font-weight="700" fill="{text_color}">Sensitivity Analysis: FCFS vs. Battery-Aware Dispatcher (BAPA)</text>',
        f'<text x="{width/2}" y="58" text-anchor="middle" font-family="DejaVu Sans, Liberation Sans, Arial, sans-serif" font-size="13.5" fill="{subtext_color}">Extreme Heatwave (1.405x) | n = 10 paired seeds per configuration | Error bars show ±95% Student-t CI</text>',
        # Legend
        f'<line x1="520" y1="80" x2="552" y2="80" stroke="{fcfs_color}" stroke-width="3"/>',
        f'<circle cx="536" cy="80" r="4.5" fill="{fcfs_color}"/>',
        f'<text x="560" y="84" font-family="DejaVu Sans, Liberation Sans, Arial, sans-serif" font-size="13" font-weight="600" fill="{text_color}">Baseline (FCFS + Greedy)</text>',
        f'<line x1="765" y1="80" x2="797" y2="80" stroke="{bapa_color}" stroke-width="3"/>',
        f'<circle cx="781" cy="80" r="4.5" fill="{bapa_color}"/>',
        f'<text x="805" y="84" font-family="DejaVu Sans, Liberation Sans, Arial, sans-serif" font-size="13" font-weight="600" fill="{text_color}">Proposed (Battery-Aware / BAPA)</text>',
    ]

    for row_idx, (metric_key, y_label, floor_zero, ceil_100) in enumerate(panels_metrics):
        for col_idx, sweep in enumerate(SWEEPS):
            sweep_param = sweep["sweep_param"]
            x_vals = [float(v) for v in sweep["values"]]
            sub = df_summary[df_summary["sweep_param"] == sweep_param]

            fcfs_rows = sub[sub["algorithm"].str.contains("FCFS")].sort_values("param_value")
            bapa_rows = sub[sub["algorithm"].str.contains("Battery-Aware")].sort_values("param_value")

            all_y: List[float] = []
            for df_pol in (fcfs_rows, bapa_rows):
                for _, r in df_pol.iterrows():
                    all_y.append(float(r[f"{metric_key}_ci95_low"]))
                    all_y.append(float(r[f"{metric_key}_ci95_high"]))
            y_lo, y_hi = _nice_bounds(all_y, floor_zero=floor_zero, ceil_100=ceil_100)
            if ceil_100:
                y_hi = max(y_hi, 104.0)

            px = margin_left + col_idx * (panel_w + col_gap)
            py = margin_top + 16 + row_idx * (panel_h + row_gap)

            svg_parts.append(f'<rect x="{px}" y="{py}" width="{panel_w}" height="{panel_h}" fill="{panel_bg}" stroke="#cbd5e1" stroke-width="1" rx="4"/>')

            # Gridlines & Y ticks (5 ticks)
            for t_i in range(5):
                frac = t_i / 4.0
                gy = py + panel_h - frac * panel_h
                tick_val = y_lo + frac * (y_hi - y_lo)
                svg_parts.append(f'<line x1="{px}" y1="{gy:.1f}" x2="{px + panel_w}" y2="{gy:.1f}" stroke="{grid_color}" stroke-width="1"/>')
                svg_parts.append(f'<text x="{px - 8}" y="{gy + 4:.1f}" text-anchor="end" font-family="DejaVu Sans, Liberation Sans, Arial, sans-serif" font-size="11" fill="{subtext_color}">{tick_val:.1f}</text>')

            # X ticks
            x_min, x_max = min(x_vals), max(x_vals)
            pad_x = 0.08 * panel_w

            def map_x(xv: float) -> float:
                if math.isclose(x_max, x_min):
                    return px + 0.5 * panel_w
                return px + pad_x + ((xv - x_min) / (x_max - x_min)) * (panel_w - 2 * pad_x)

            def map_y(yv: float) -> float:
                return py + panel_h - ((yv - y_lo) / (y_hi - y_lo)) * panel_h

            for xv in x_vals:
                gx = map_x(xv)
                svg_parts.append(f'<line x1="{gx:.1f}" y1="{py + panel_h}" x2="{gx:.1f}" y2="{py + panel_h + 5}" stroke="{axis_color}" stroke-width="1"/>')
                lbl = f"{int(xv)}" if float(xv).is_integer() else f"{xv:.1f}"
                svg_parts.append(f'<text x="{gx:.1f}" y="{py + panel_h + 19}" text-anchor="middle" font-family="DejaVu Sans, Liberation Sans, Arial, sans-serif" font-size="11" fill="{subtext_color}">{lbl}</text>')

            # Panel axes border
            svg_parts.append(f'<line x1="{px}" y1="{py}" x2="{px}" y2="{py + panel_h}" stroke="{axis_color}" stroke-width="1.2"/>')
            svg_parts.append(f'<line x1="{px}" y1="{py + panel_h}" x2="{px + panel_w}" y2="{py + panel_h}" stroke="{axis_color}" stroke-width="1.2"/>')

            # Plot series (slight horizontal offset so overlapping error bars stay legible)
            for df_pol, color, dx in ((fcfs_rows, fcfs_color, -3.5), (bapa_rows, bapa_color, 3.5)):
                pts = []
                for _, r in df_pol.iterrows():
                    cx = map_x(float(r["param_value"])) + dx
                    cy = map_y(float(r[f"{metric_key}_mean"]))
                    cy_lo = map_y(max(y_lo, float(r[f"{metric_key}_ci95_low"])))
                    cy_hi = map_y(min(y_hi, float(r[f"{metric_key}_ci95_high"])))
                    pts.append((cx, cy, cy_lo, cy_hi))

                poly_str = " ".join(f"{cx:.1f},{cy:.1f}" for cx, cy, _, _ in pts)
                svg_parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.4" points="{poly_str}"/>')

                for cx, cy, cy_lo, cy_hi in pts:
                    svg_parts.append(f'<line x1="{cx:.1f}" y1="{cy_lo:.1f}" x2="{cx:.1f}" y2="{cy_hi:.1f}" stroke="{color}" stroke-width="1.4" opacity="0.85"/>')
                    svg_parts.append(f'<line x1="{cx - 4:.1f}" y1="{cy_lo:.1f}" x2="{cx + 4:.1f}" y2="{cy_lo:.1f}" stroke="{color}" stroke-width="1.4" opacity="0.85"/>')
                    svg_parts.append(f'<line x1="{cx - 4:.1f}" y1="{cy_hi:.1f}" x2="{cx + 4:.1f}" y2="{cy_hi:.1f}" stroke="{color}" stroke-width="1.4" opacity="0.85"/>')
                    svg_parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4" fill="{color}" stroke="#ffffff" stroke-width="1"/>')

            # Titles and axis labels
            if row_idx == 0:
                svg_parts.append(f'<text x="{px + panel_w/2:.1f}" y="{py - 12}" text-anchor="middle" font-family="DejaVu Sans, Liberation Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="{text_color}">Sweep: {html.escape(sweep["sweep_label"])}</text>')
            if col_idx == 0:
                ymid = py + panel_h / 2
                svg_parts.append(f'<text x="{px - 48}" y="{ymid:.1f}" text-anchor="middle" transform="rotate(-90 {px - 48} {ymid:.1f})" font-family="DejaVu Sans, Liberation Sans, Arial, sans-serif" font-size="12.5" font-weight="600" fill="{text_color}">{html.escape(y_label)}</text>')
            svg_parts.append(f'<text x="{px + panel_w/2:.1f}" y="{py + panel_h + 39}" text-anchor="middle" font-family="DejaVu Sans, Liberation Sans, Arial, sans-serif" font-size="12" font-weight="600" fill="{subtext_color}">{html.escape(sweep["sweep_label"])}</text>')

    svg_parts.append("</svg>")
    return "\n".join(svg_parts)


def _fmt_p(p: float | None) -> str:
    if p is None:
        return "N/A"
    if p < 0.001:
        return f"{p:.2e}"
    return f"{p:.4f}"


def build_sensitivity_markdown(df_summary: pd.DataFrame, df_stats: pd.DataFrame) -> str:
    lines = [
        "# Sensitivity Analysis: FCFS vs. Battery-Aware Dispatcher (BAPA)",
        "",
        "**Generated By:** `results/run_sensitivity_analysis.py`  ",
        "**Replications:** $n = 10$ paired random seeds (`42, 101, 202, 303, 404, 505, 606, 707, 808, 909`) per configuration  ",
        "**Baseline Scenario:** Extreme Heatwave (`1.405x`), `35` orders, `480.0 min` horizon, `recharge_threshold_soc = 0.35`, default `fleet_size = 4`, `charging_bays = 2`, `arrival_rate = 8.0 orders/hr`  ",
        "**Confidence Intervals:** Two-sided 95% Student-$t$ confidence intervals ($t_{0.975, 9} = 2.262$) reported as `Mean ± 95% CI`  ",
        "",
        "![Sensitivity Analysis Chart](sensitivity_analysis.png)",
        "",
        "---",
        "",
    ]

    for sweep in SWEEPS:
        param = sweep["sweep_param"]
        label = sweep["sweep_label"]
        lines.extend([
            f"## {label} Sweep (Mean ± 95% CI, $n = 10$ Seeds)",
            "",
            f"| {label} | Policy | Delivery Success (%) | Mission Success (%) | Lost Drones | Reserve Violations | Avg Delivery Time (min) | Charging Wait (min) |",
            "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
        ])

        sub = df_summary[df_summary["sweep_param"] == param]
        for _, r in sub.iterrows():
            short_algo = "FCFS" if "FCFS" in r["algorithm"] else "BAPA"
            val_str = f"{int(r['param_value'])}" if float(r["param_value"]).is_integer() else f"{r['param_value']:.1f}"
            lines.append(
                f"| `{val_str}` | **{short_algo}** | "
                f"{r['delivery_success_rate_pct_mean']:.2f} ± {r['delivery_success_rate_pct_ci95']:.2f} | "
                f"{r['mission_success_rate_pct_mean']:.2f} ± {r['mission_success_rate_pct_ci95']:.2f} | "
                f"{r['failed_drones_mean']:.2f} ± {r['failed_drones_ci95']:.2f} | "
                f"{r['reserve_violations_mean']:.2f} ± {r['reserve_violations_ci95']:.2f} | "
                f"{r['avg_delivery_time_min_mean']:.2f} ± {r['avg_delivery_time_min_ci95']:.2f} | "
                f"{r['total_charging_wait_min_mean']:.2f} ± {r['total_charging_wait_min_ci95']:.2f} |"
            )
        lines.append("")

    lines.extend([
        "---",
        "",
        "## Paired Statistical Tests Across Sensitivity Configurations ($n = 10$ Pairs)",
        "",
        "| Sweep | Value | Metric | $\\Delta$ (BAPA − FCFS) | Paired $t$ ($df=9$) | $t$-test $p$ | Wilcoxon $W$ | Wilcoxon $p$ |",
        "| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |",
    ])

    for _, r in df_stats[df_stats["metric"].isin(["mission_success_rate_pct", "reserve_violations"])].iterrows():
        val_str = f"{int(r['param_value'])}" if float(r["param_value"]).is_integer() else f"{r['param_value']:.1f}"
        t_str = f"{r['t_stat']:.3f}" if pd.notna(r["t_stat"]) else "N/A"
        w_str = f"{r['wilcoxon_w']:.1f}" if pd.notna(r["wilcoxon_w"]) else "N/A"
        lines.append(
            f"| `{r['sweep_param']}` | `{val_str}` | `{r['metric']}` | "
            f"{r['mean_diff_bapa_minus_fcfs']:+.3f} | {t_str} | {_fmt_p(r['t_p_value'] if pd.notna(r['t_p_value']) else None)} | "
            f"{w_str} | {_fmt_p(r['wilcoxon_p_value'] if pd.notna(r['wilcoxon_p_value']) else None)} |"
        )

    lines.append("")
    lines.extend([
        "*Note on `arrival_rate_per_hr = 2.0` within the `480.0 min` (8-hour) horizon: generating 35 Poisson orders at 2 orders/hr spans ~17.5 expected hours, so only ~16 orders arrive before `t = 480.0 min`, bounding both policies' within-horizon completion near ~43%.*",
        "",
    ])
    return "\n".join(lines)


if __name__ == "__main__":
    results_dir = Path(__file__).resolve().parent
    results_dir.mkdir(parents=True, exist_ok=True)

    df_seed, df_summary, df_stats = run_sensitivity_experiments()

    seed_csv = results_dir / "sensitivity_per_seed.csv"
    summary_csv = results_dir / "sensitivity_summary.csv"
    svg_path = results_dir / "sensitivity_analysis.svg"
    png_path = results_dir / "sensitivity_analysis.png"
    md_path = results_dir / "SENSITIVITY_ANALYSIS.md"

    df_seed.to_csv(seed_csv, index=False)
    df_summary.to_csv(summary_csv, index=False)

    svg_content = build_sensitivity_svg(df_summary)
    svg_path.write_text(svg_content, encoding="utf-8")

    rsvg_bin = shutil.which("rsvg-convert")
    if rsvg_bin:
        subprocess.run([rsvg_bin, "-o", str(png_path), str(svg_path)], check=True)

    md_path.write_text(build_sensitivity_markdown(df_summary, df_stats), encoding="utf-8")

    print(f"Saved {len(df_seed)} sensitivity per-seed rows to {seed_csv}")
    print(f"Saved {len(df_summary)} sensitivity summary rows to {summary_csv}")
    print(f"Saved SVG chart to {svg_path}")
    if rsvg_bin:
        print(f"Rendered PNG chart to {png_path}")
    print(f"Saved Markdown report to {md_path}")
