#!/usr/bin/env python3
"""Simulated chiller-surge early-warning prototype.

Deterministic SPC only: frozen healthy baseline, EWMA drift, multi-parameter
agreement, persistence-gated alerts, human approval for any action.
This is NOT validated on real plant data and must not control equipment.
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent
N = 5000
DEGRADATION_START = 3720
SURGE_AT = 4420
BASELINE_END = 3000
SEED = 47


@dataclass
class Series:
    name: str
    unit: str
    values: np.ndarray


def simulate(seed: int = SEED) -> dict[str, Series]:
    rng = np.random.default_rng(seed)
    t = np.arange(N)
    ramp = np.clip((t - DEGRADATION_START) / (SURGE_AT - DEGRADATION_START), 0, 1)
    ramp = ramp**1.15
    post = t >= SURGE_AT

    def make(base: float, rise: float, noise: float, post_noise: float) -> np.ndarray:
        x = base + rise * ramp + rng.normal(0, noise, N)
        x[post] += rng.normal(0, post_noise, post.sum())
        return x

    return {
        "discharge_temp_f": Series("Discharge temperature", "°F", make(110, 16, 1.4, 6)),
        "condenser_pressure_psi": Series("Condenser pressure", "PSI", make(180, 25, 1.8, 9)),
        "motor_current_pct_rla": Series("Motor current", "%RLA", make(74, 24, 2.2, 11)),
        "vibration_mm_s": Series("Vibration", "mm/s", np.clip(make(2.5, 3.5, 0.25, 1.8), 0.2, None)),
    }


def ewma(x: np.ndarray, alpha: float = 0.02) -> np.ndarray:
    y = np.empty_like(x, dtype=float)
    y[0] = x[0]
    for i in range(1, len(x)):
        y[i] = alpha * x[i] + (1 - alpha) * y[i - 1]
    return y


def analyze(data: dict[str, Series]) -> dict:
    z_ewma: dict[str, np.ndarray] = {}
    baseline: dict[str, dict[str, float]] = {}
    for key, s in data.items():
        mu = float(np.mean(s.values[:BASELINE_END]))
        sigma = float(np.std(s.values[:BASELINE_END], ddof=1))
        baseline[key] = {"mean": mu, "sigma": sigma, "warn_2sigma": mu + 2 * sigma, "limit_3sigma": mu + 3 * sigma}
        z_ewma[key] = (ewma(s.values) - mu) / sigma

    z = np.vstack(list(z_ewma.values()))
    # Positive drift only; cap each channel so one sensor cannot dominate.
    composite = np.mean(np.clip(z, 0, 8), axis=0)
    agreeing = np.sum(z >= 2.0, axis=0)

    raw_level = np.zeros(N, dtype=int)  # 0 normal, 1 watch, 2 early warning, 3 critical
    raw_level[(composite >= 1.5) & (agreeing >= 2)] = 1
    raw_level[(composite >= 2.5) & (agreeing >= 3)] = 2
    raw_level[(composite >= 4.0) & (agreeing >= 3)] = 3

    # Persistence: a level must hold 30 consecutive minutes before escalation.
    level = np.zeros(N, dtype=int)
    for target in (1, 2, 3):
        run = 0
        for i in range(N):
            run = run + 1 if raw_level[i] >= target else 0
            if run >= 30:
                level[i] = max(level[i], target)
    # Latch highest reached level after first sustained escalation (operator review state).
    level = np.maximum.accumulate(level)

    def first_at(target: int) -> int | None:
        idx = np.flatnonzero(level >= target)
        return int(idx[0]) if len(idx) else None

    false_alert_minutes = int(np.sum(level[:DEGRADATION_START] > 0))
    metrics = {
        "status": "SIMULATED_PROTOTYPE_NOT_VALIDATED",
        "seed": SEED,
        "baseline_minutes": BASELINE_END,
        "degradation_start_min": DEGRADATION_START,
        "surge_at_min": SURGE_AT,
        "first_watch_min": first_at(1),
        "first_early_warning_min": first_at(2),
        "first_critical_min": first_at(3),
        "false_alert_minutes_before_degradation": false_alert_minutes,
        "human_gate": "Operator approval required before load change, inspection work order, or shutdown. No autonomous control.",
    }
    for name, minute in [("watch", metrics["first_watch_min"]), ("early_warning", metrics["first_early_warning_min"]), ("critical", metrics["first_critical_min"])]:
        metrics[f"{name}_lead_minutes"] = None if minute is None else SURGE_AT - minute
    return {"baseline": baseline, "z_ewma": z_ewma, "composite": composite, "agreeing": agreeing, "level": level, "metrics": metrics}


def write_outputs(data: dict[str, Series], result: dict) -> None:
    t = np.arange(N)
    level = result["level"]
    metrics = result["metrics"]

    with (OUT / "simulated_timeseries.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["minute", *data.keys(), "composite_ewma_z", "channels_agreeing", "alert_level"])
        for i in range(N):
            w.writerow([i, *[round(float(data[k].values[i]), 4) for k in data], round(float(result["composite"][i]), 4), int(result["agreeing"][i]), int(level[i])])

    (OUT / "metrics.json").write_text(json.dumps({"metrics": metrics, "frozen_baseline": result["baseline"]}, indent=2) + "\n")

    fig, axes = plt.subplots(6, 1, figsize=(14, 16), sharex=True)
    fig.suptitle("SIMULATED Chiller Surge Early-Warning Prototype\nFrozen baseline + EWMA drift + persistence-gated alerts — not validated on plant data", fontsize=14, fontweight="bold")
    for ax, (key, s) in zip(axes[:4], data.items()):
        b = result["baseline"][key]
        ax.plot(t, s.values, lw=0.5, alpha=0.65, label=s.name)
        ax.plot(t, ewma(s.values), color="black", lw=1.2, label="EWMA")
        ax.axhline(b["warn_2sigma"], color="darkorange", ls=":", label="Frozen +2σ")
        ax.axhline(b["limit_3sigma"], color="red", ls=":", label="Frozen +3σ")
        ax.set_ylabel(s.unit)
        ax.set_title(s.name, loc="left", fontsize=11)
        ax.legend(ncol=4, fontsize=8)
        ax.grid(alpha=0.2)

    ax = axes[4]
    ax.plot(t, result["composite"], color="#12355b", lw=0.8)
    for y, label, color in [(1.5, "Watch", "goldenrod"), (2.5, "Early warning", "darkorange"), (4.0, "Critical", "red")]:
        ax.axhline(y, color=color, ls="--", label=label)
    ax.set_ylabel("Mean capped EWMA z")
    ax.set_title("Composite drift score (multi-parameter agreement required)", loc="left", fontsize=11)
    ax.legend(ncol=3, fontsize=8)
    ax.grid(alpha=0.2)

    ax = axes[5]
    ax.step(t, level, where="post", color="darkred", lw=1.4)
    ax.set_yticks([0, 1, 2, 3], ["Normal", "Watch", "Early warning", "Critical"])
    ax.set_xlabel("Time (minutes)")
    ax.set_title("Persistence-gated alert state (30 min sustained; human approval required)", loc="left", fontsize=11)
    ax.grid(alpha=0.2)

    for ax in axes:
        ax.axvline(DEGRADATION_START, color="gray", ls="--", lw=1)
        ax.axvline(SURGE_AT, color="red", lw=1.4)
    axes[0].text(DEGRADATION_START, axes[0].get_ylim()[1], " degradation start", va="top", fontsize=8, color="gray")
    axes[0].text(SURGE_AT, axes[0].get_ylim()[1], " surge", va="top", fontsize=8, color="red")

    fig.tight_layout(rect=[0, 0, 1, 0.965])
    fig.savefig(OUT / "chiller_surge_prototype_corrected.png", dpi=170)
    plt.close(fig)


def main() -> None:
    data = simulate()
    result = analyze(data)
    write_outputs(data, result)
    print(json.dumps(result["metrics"], indent=2))


if __name__ == "__main__":
    main()
