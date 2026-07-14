"""
StadiumIQ — Crowd Density Simulator
=====================================
Simulates realistic crowd density data for 11 stadium zones.
In production, this would be replaced with real IoT sensor feeds,
computer-vision crowd counting, or turnstile telemetry data.
"""

import math
import random
import time
from datetime import datetime, timezone
from typing import Dict, List


# ---------------------------------------------------------------------------
# Stadium zone definitions
# ---------------------------------------------------------------------------
STADIUM_ZONES = [
    {"id": "A", "name": "North Gate (Main Entry)",  "capacity": 8000,  "type": "gate"},
    {"id": "B", "name": "South Gate",               "capacity": 6000,  "type": "gate"},
    {"id": "C", "name": "East Gate",                "capacity": 5000,  "type": "gate"},
    {"id": "D", "name": "West Gate (VIP)",           "capacity": 3000,  "type": "gate"},
    {"id": "E", "name": "Lower Bowl — North",        "capacity": 15000, "type": "seating"},
    {"id": "F", "name": "Lower Bowl — South",        "capacity": 15000, "type": "seating"},
    {"id": "G", "name": "Upper Deck — East",         "capacity": 12000, "type": "seating"},
    {"id": "H", "name": "Upper Deck — West",         "capacity": 12000, "type": "seating"},
    {"id": "I", "name": "Concourse Level 1",         "capacity": 5000,  "type": "concourse"},
    {"id": "J", "name": "Concourse Level 2",         "capacity": 4000,  "type": "concourse"},
    {"id": "K", "name": "Fan Zone / Plaza",          "capacity": 10000, "type": "fanzone"},
]


def _time_based_factor() -> float:
    """
    Return a crowd density multiplier based on simulated match time phases.
    Mirrors real patterns: gates busy pre-match, seating full during,
    exits busy post-match.
    """
    # Use seconds since epoch modulo a 3-hour match cycle (10800s)
    cycle_position = (time.time() % 10800) / 10800  # 0.0 → 1.0

    if cycle_position < 0.15:
        # Pre-match: gates filling up, concourses busy
        return 0.4 + cycle_position * 3.5
    elif cycle_position < 0.20:
        # Kick-off surge
        return 0.95 + random.uniform(-0.03, 0.03)
    elif cycle_position < 0.55:
        # First half: mostly seated
        return 0.85 + random.uniform(-0.05, 0.10)
    elif cycle_position < 0.65:
        # Half-time: concourses and fan zone spike
        return 0.70 + random.uniform(-0.05, 0.15)
    elif cycle_position < 0.95:
        # Second half: mostly seated again
        return 0.88 + random.uniform(-0.05, 0.08)
    else:
        # Post-match exodus
        return max(0.1, 0.95 - (cycle_position - 0.95) * 10)


def _zone_factor(zone: Dict, base: float) -> float:
    """Apply zone-type modifiers to the base crowd factor."""
    zone_type = zone["type"]
    half_time = _is_half_time()

    if zone_type == "gate":
        # Gates busy at start and end
        cycle = (time.time() % 10800) / 10800
        if cycle < 0.20 or cycle > 0.90:
            return min(1.0, base * random.uniform(1.1, 1.4))
        return base * random.uniform(0.3, 0.6)

    elif zone_type == "concourse":
        # Concourses spike at half-time
        if half_time:
            return min(1.0, base * random.uniform(1.3, 1.6))
        return base * random.uniform(0.5, 0.7)

    elif zone_type == "fanzone":
        # Fan zone busy pre-match and half-time
        cycle = (time.time() % 10800) / 10800
        if cycle < 0.25 or half_time:
            return min(1.0, base * random.uniform(1.1, 1.3))
        return base * random.uniform(0.4, 0.6)

    else:  # seating
        # Seating zones fill up at kick-off
        cycle = (time.time() % 10800) / 10800
        if 0.20 < cycle < 0.55 or 0.65 < cycle < 0.95:
            return min(1.0, base * random.uniform(0.9, 1.0))
        return base * random.uniform(0.4, 0.7)


def _is_half_time() -> bool:
    cycle = (time.time() % 10800) / 10800
    return 0.55 <= cycle <= 0.65


def _density_to_status(density: float) -> str:
    """Convert a density ratio (0-1) to a human-readable status."""
    if density >= 0.90:
        return "CRITICAL"
    elif density >= 0.75:
        return "HIGH"
    elif density >= 0.50:
        return "MODERATE"
    elif density >= 0.25:
        return "LOW"
    else:
        return "EMPTY"


def _density_to_color(density: float) -> str:
    """Return a hex color for the given density (green → yellow → red)."""
    if density >= 0.90:
        return "#FF2D2D"
    elif density >= 0.75:
        return "#FF7A00"
    elif density >= 0.50:
        return "#FFD700"
    elif density >= 0.25:
        return "#7BC67E"
    else:
        return "#2ECC71"


def get_crowd_data() -> Dict:
    """
    Generate simulated crowd density for all stadium zones.
    Returns structured data suitable for frontend visualization.
    """
    base_factor = _time_based_factor()
    zones_data: List[Dict] = []
    total_occupancy = 0
    total_capacity = 0
    critical_zones: List[str] = []

    for zone in STADIUM_ZONES:
        density = _zone_factor(zone, base_factor)
        # Add small random noise for realism
        density = max(0.0, min(1.0, density + random.uniform(-0.04, 0.04)))

        occupancy = int(zone["capacity"] * density)
        total_occupancy += occupancy
        total_capacity += zone["capacity"]

        status = _density_to_status(density)
        if status == "CRITICAL":
            critical_zones.append(zone["name"])

        zones_data.append({
            "id": zone["id"],
            "name": zone["name"],
            "type": zone["type"],
            "capacity": zone["capacity"],
            "occupancy": occupancy,
            "density": round(density, 3),
            "density_pct": f"{density * 100:.1f}%",
            "status": status,
            "color": _density_to_color(density),
        })

    overall_density = total_occupancy / total_capacity if total_capacity else 0

    # Determine match phase
    cycle = (time.time() % 10800) / 10800
    if cycle < 0.20:
        match_phase = "Pre-Match"
    elif _is_half_time():
        match_phase = "Half-Time"
    elif cycle > 0.95:
        match_phase = "Post-Match"
    else:
        match_phase = "In Play"

    return {
        "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
        "match_phase": match_phase,
        "overall_density": round(overall_density, 3),
        "overall_density_pct": f"{overall_density * 100:.1f}%",
        "total_occupancy": total_occupancy,
        "total_capacity": total_capacity,
        "critical_zones": critical_zones,
        "zones": zones_data,
        "alerts": _generate_alerts(zones_data, match_phase),
    }


def _generate_alerts(zones: List[Dict], phase: str) -> List[Dict]:
    """Generate operational alerts based on crowd data."""
    alerts = []

    for zone in zones:
        if zone["status"] == "CRITICAL":
            alerts.append({
                "level": "HIGH",
                "zone": zone["name"],
                "message": (
                    f"⚠️ CRITICAL OVERCROWDING: {zone['name']} at "
                    f"{zone['density_pct']} capacity ({zone['occupancy']:,} people). "
                    "Immediate crowd diversion required."
                ),
            })
        elif zone["status"] == "HIGH" and zone["type"] == "gate":
            alerts.append({
                "level": "MEDIUM",
                "zone": zone["name"],
                "message": (
                    f"🔶 Gate congestion at {zone['name']} "
                    f"({zone['density_pct']}). Consider opening overflow lanes."
                ),
            })

    if phase == "Half-Time":
        alerts.append({
            "level": "INFO",
            "zone": "All Concourses",
            "message": "ℹ️ Half-time: Expect concourse surge. Activate extra concession staff.",
        })

    if phase == "Post-Match":
        alerts.append({
            "level": "INFO",
            "zone": "All Gates",
            "message": "ℹ️ Post-match exodus underway. Activate all exit lanes. Deploy crowd guides.",
        })

    return alerts
