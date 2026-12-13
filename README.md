# Simulated Chiller Surge Early-Warning Prototype

Corrected rebuild of the Dec 13, 2026 dashboard concept. **Simulated data only; not validated on plant data; no equipment control.**

## Method
- Frozen healthy baseline from the first 3,000 simulated minutes; +2σ/+3σ limits do not chase degradation.
- EWMA drift per channel (discharge temperature, condenser pressure, motor current, vibration).
- Composite score is the mean of capped positive EWMA z-scores.
- Alerts require multi-parameter agreement and 30 consecutive minutes of persistence.
- Alert state latches for operator review. A human must approve any load change, inspection, work order, or shutdown.

## Result on the seeded scenario
- Degradation starts minute 3,720; surge minute 4,420.
- Watch minute 3,931 (489 min lead).
- Early Warning minute 3,970 (450 min / 7.5 h lead).
- Critical minute 4,054 (366 min lead).
- False-alert minutes before degradation: 0 in this seeded simulation.

These are simulation outputs, not field performance claims.

## Run
```bash
python3 chiller_surge_prototype.py
python3 -m unittest -v
```

Outputs: corrected dashboard PNG, simulated CSV, metrics JSON.

## Still required for real validation
Evaporator pressure/temperature and lift, guide-vane position, chilled/condenser-water flow and temperatures, tower status, refrigerant and compressor surge map, sensor definitions/provenance, held-out surge and normal periods, false alarms per week, sensitivity, and missed-event analysis.


## V2 additions — ingestion quality gate + response staging
`ingestion_and_response.py` adds:
- Read-only trend-point frames with point ID, timestamp, value, unit, and quality flag.
- Fail-closed validation: missing, stale, bad-quality, non-finite, or wrong-unit points return `INSUFFICIENT_DATA`, never Normal.
- One-sided CUSUM drift accumulation (first reaches 5 at minute 3,830 in the seeded scenario).
- Human-gated response checklist/draft work-order staging with `setpoint_writes: []` by design.

Run: `python3 ingestion_and_response.py`

## Backtest scorer — ready for historian data
`backtest_scorer.py` scores a real historian CSV against pre-registered thresholds: lead-time median/range, missed events, false Early Warning minutes per week, and insufficient-data rows counted separately (never Normal). It reproduces the 450-minute lead on the simulated scenario. Historian validation and shadow-mode protocols are in `VALIDATION_PLAN.md`; a read-only data-request draft is in `DATA_REQUEST_TEMPLATE.md`. Both are ready and awaiting site data — no site data has been received or scored yet.

Tests: **12/12 pass** across all three test files (`python3 -m unittest discover -v`), including missing, stale, bad-quality, and wrong-unit failure cases.
