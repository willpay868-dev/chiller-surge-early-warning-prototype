"""Backtest scorer ready for real historian exports.

Input CSV columns: timestamp, discharge_temp_f, condenser_pressure_psi,
motor_current_pct_rla, vibration_mm_s, quality (optional; GOOD assumed only
when the column is absent), event (optional; 1 at surge/near-surge timestamps).

Thresholds are pre-registered constants below. Do not tune on held-out events.
"""
from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path
from statistics import median

import numpy as np

from chiller_surge_prototype import Series, ewma

CHANNELS = ["discharge_temp_f", "condenser_pressure_psi", "motor_current_pct_rla", "vibration_mm_s"]
WATCH_Z, EARLY_Z, CRITICAL_Z = 1.5, 2.5, 4.0
PERSISTENCE_MINUTES = 30


def load_csv(path: Path) -> tuple[list[datetime], dict[str, Series], np.ndarray, np.ndarray]:
    rows = list(csv.DictReader(path.open()))
    if not rows:
        raise ValueError("empty CSV")
    times = [datetime.fromisoformat(r["timestamp"]) for r in rows]
    data = {c: Series(c, "", np.array([float(r[c]) for r in rows])) for c in CHANNELS}
    quality_ok = np.array([r.get("quality", "GOOD") == "GOOD" for r in rows])
    events = np.array([int(float(r.get("event", 0) or 0)) for r in rows])
    return times, data, quality_ok, events


def score(times, data, quality_ok, events, baseline_end: int) -> dict:
    n = len(times)
    if not (0 < baseline_end < n):
        raise ValueError("baseline_end must be inside the dataset")
    z_channels = []
    for series in data.values():
        base = series.values[:baseline_end]
        mu, sigma = float(np.mean(base)), float(np.std(base, ddof=1))
        if sigma <= 0:
            raise ValueError(f"zero baseline variance in {series.name}")
        z_channels.append((ewma(series.values) - mu) / sigma)
    z = np.vstack(z_channels)
    composite = np.mean(np.clip(z, 0, 8), axis=0)
    agreeing = np.sum(z >= 2.0, axis=0)

    raw = np.zeros(n, dtype=int)
    raw[(composite >= WATCH_Z) & (agreeing >= 2)] = 1
    raw[(composite >= EARLY_Z) & (agreeing >= 3)] = 2
    raw[(composite >= CRITICAL_Z) & (agreeing >= 3)] = 3
    raw[~quality_ok] = 0  # insufficient data never counts as an alert or as Normal evidence

    level = np.zeros(n, dtype=int)
    for target in (1, 2, 3):
        run = 0
        for i in range(n):
            run = run + 1 if raw[i] >= target else 0
            if run >= PERSISTENCE_MINUTES:
                level[i] = max(level[i], target)

    event_idx = np.flatnonzero(events == 1)
    leads: dict[str, list[float]] = {"watch": [], "early_warning": [], "critical": []}
    missed = 0
    for idx in event_idx:
        found = False
        for name, target in [("watch", 1), ("early_warning", 2), ("critical", 3)]:
            hits = np.flatnonzero(level[: idx + 1] >= target)
            # Only count an alert after the previous event (or baseline) to avoid double-counting.
            prior = event_idx[event_idx < idx]
            start = int(prior[-1]) + 1 if len(prior) else baseline_end
            hits = hits[hits >= start]
            if len(hits):
                leads[name].append((times[idx] - times[hits[0]]).total_seconds() / 60)
                if target == 2:
                    found = True
        if not found:
            missed += 1

    # False alerts: alert episodes outside a 24h pre-event window, normalized per week.
    in_event_window = np.zeros(n, dtype=bool)
    for idx in event_idx:
        in_event_window[max(0, idx - 1440): idx + 1] = True
    false_minutes = int(np.sum((level >= 2) & ~in_event_window & quality_ok))
    total_weeks = max((times[-1] - times[0]).total_seconds() / (7 * 24 * 3600), 1e-9)

    def summarize(values: list[float]) -> dict:
        if not values:
            return {"count": 0, "median_lead_minutes": None, "range_lead_minutes": None}
        return {"count": len(values), "median_lead_minutes": median(values), "range_lead_minutes": [min(values), max(values)]}

    return {
        "status": "BACKTEST_SCORE_PRE_REGISTERED_THRESHOLDS",
        "rows": n,
        "baseline_rows": baseline_end,
        "events": int(len(event_idx)),
        "missed_events_no_early_warning": missed,
        "lead_times": {k: summarize(v) for k, v in leads.items()},
        "false_early_warning_minutes_outside_24h_event_windows": false_minutes,
        "false_early_warning_minutes_per_week": false_minutes / total_weeks,
        "insufficient_data_rows": int(np.sum(~quality_ok)),
        "thresholds": {"watch_z": WATCH_Z, "early_warning_z": EARLY_Z, "critical_z": CRITICAL_Z, "persistence_minutes": PERSISTENCE_MINUTES},
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--baseline-end", type=int, required=True, help="rows of reviewed healthy baseline")
    args = parser.parse_args()
    print(json.dumps(score(*load_csv(args.csv_path), args.baseline_end), indent=2))


if __name__ == "__main__":
    main()
