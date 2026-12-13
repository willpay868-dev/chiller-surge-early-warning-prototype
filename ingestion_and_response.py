"""Read-only ingestion simulator + fail-closed quality gate + human response staging.

No BACnet writes, no setpoint commands, no autonomous control.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import numpy as np

from chiller_surge_prototype import analyze, simulate

REQUIRED_POINTS = {
    "discharge_temp_f": "°F",
    "condenser_pressure_psi": "PSI",
    "motor_current_pct_rla": "%RLA",
    "vibration_mm_s": "mm/s",
}
LEVEL_NAMES = {0: "NORMAL", 1: "WATCH", 2: "EARLY_WARNING", 3: "CRITICAL"}


@dataclass(frozen=True)
class TrendPoint:
    point_id: str
    timestamp: datetime
    value: float | None
    unit: str
    quality: str  # GOOD, STALE, BAD, MISSING


def cusum_positive(z: np.ndarray, reference_k: float = 0.5) -> np.ndarray:
    """One-sided CUSUM for sustained positive drift in standardized units."""
    out = np.zeros_like(z, dtype=float)
    running = 0.0
    for i, value in enumerate(z):
        running = max(0.0, running + float(value) - reference_k)
        out[i] = running
    return out


def validate_frame(points: list[TrendPoint], expected_time: datetime, max_age_minutes: int = 2) -> dict:
    """Fail closed: any required point missing/stale/bad/wrong-unit => INSUFFICIENT_DATA."""
    by_id = {p.point_id: p for p in points}
    problems: list[str] = []
    for point_id, unit in REQUIRED_POINTS.items():
        p = by_id.get(point_id)
        if p is None:
            problems.append(f"{point_id}: missing")
            continue
        if p.unit != unit:
            problems.append(f"{point_id}: wrong unit {p.unit!r}, expected {unit!r}")
        if p.quality != "GOOD" or p.value is None or not np.isfinite(p.value):
            problems.append(f"{point_id}: quality={p.quality}")
        age = abs((expected_time - p.timestamp).total_seconds()) / 60
        if age > max_age_minutes:
            problems.append(f"{point_id}: stale by {age:.1f} min")
    if problems:
        return {"state": "INSUFFICIENT_DATA", "problems": problems, "action_allowed": False}
    return {"state": "DATA_OK", "problems": [], "action_allowed": False}  # analysis only; control never allowed here


def response_checklist(level: int, contributing: list[str]) -> dict:
    """Stage recommendations only. A human operator approves every action."""
    if level == 0:
        actions = ["Continue normal monitoring."]
    elif level == 1:
        actions = ["Verify sensor validity and trend quality.", "Review tower, pump, and condenser-water flow status."]
    elif level == 2:
        actions = [
            "Notify operator and stage a draft work order.",
            "Inspect cooling tower, strainers, condenser-water flow, and approach temperatures.",
            "Check charge/metering indicators and OEM surge guidance.",
            "Operator decides whether load or sequencing changes are appropriate.",
        ]
    else:
        actions = [
            "Page responsible operator/facility manager.",
            "Follow OEM/site surge response procedure.",
            "Operator decides on load reduction, chiller staging, or shutdown.",
            "Preserve trend data for post-event review.",
        ]
    return {
        "alert_level": LEVEL_NAMES[level],
        "contributing_factors": contributing,
        "staged_actions": actions,
        "setpoint_writes": [],
        "human_approval_required": True,
    }


def demo() -> dict:
    data = simulate()
    result = analyze(data)
    composite_cusum = cusum_positive(result["composite"])
    first_cusum_5 = int(np.flatnonzero(composite_cusum >= 5)[0])
    minute = int(result["metrics"]["first_early_warning_min"])
    start = datetime(2026, 12, 13, tzinfo=timezone.utc)
    frame = [
        TrendPoint(point_id, start + timedelta(minutes=minute), float(data[point_id].values[minute]), unit, "GOOD")
        for point_id, unit in REQUIRED_POINTS.items()
    ]
    contributing = [data[k].name for k, z in result["z_ewma"].items() if z[minute] >= 2]
    return {
        "mode": "READ_ONLY_SHADOW_SIMULATION",
        "frame_validation": validate_frame(frame, start + timedelta(minutes=minute)),
        "cusum_first_reaches_5_min": first_cusum_5,
        "early_warning": response_checklist(2, contributing),
    }


if __name__ == "__main__":
    import json

    print(json.dumps(demo(), indent=2))
