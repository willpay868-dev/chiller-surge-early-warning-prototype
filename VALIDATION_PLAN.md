# Historian Validation + Shadow-Mode Plan

Status: plan only. No site data, BAS access, deployment, or operator feedback exists yet.

## Data request checklist
For each chiller, request read-only historian export with point IDs, units, quality flags, and sample interval:
- Discharge temperature/pressure; condenser and evaporator pressure/temperature; calculated lift.
- Motor current/%RLA, guide-vane position or VSD speed, run status, operating mode.
- Chilled-water supply/return temperature and flow; condenser-water supply/return temperature and flow.
- Cooling-tower fan/pump status, approach temperatures, oil pressure/temperature, vibration where available.
- Alarm/event log with surge, near-surge, trip, maintenance, sensor replacement, and operator-action timestamps.
- OEM model, refrigerant, compressor map/surge guidance, and site sequence of operations.

## Backtest protocol
1. Split by time and event; never tune on the held-out event being scored.
2. Freeze baselines from reviewed healthy periods, separated by operating mode/load bin.
3. Score Watch/Early Warning/Critical lead time for each event; report median and range, not one best case.
4. Score long normal periods for false alerts per week and alert minutes per shift.
5. Report missed events and insufficient-data periods separately; bad data is not Normal.
6. Stress-test dropout, frozen sensor, wrong unit, clock drift, and mode change.
7. Pre-register thresholds before held-out scoring; log every threshold change with reason and approver.

## Shadow-mode protocol
- Read-only connection or historian feed; no setpoint writes, no equipment commands.
- Alerts go to a review log first, not directly to operators, until false-alarm burden is known.
- Operators record: alert seen, plant condition, action taken, whether alert was useful, and any missed event.
- Weekly review of false alerts, missed events, data-quality failures, and threshold changes.
- Exit criteria agreed with site/OEM before any operational alerting; control integration remains a separate engineered project.

## Claim ladder
- Now: simulated prototype, 10/10 tests, seeded 450-minute Early Warning lead.
- After backtest: performance on named historian dataset with dates, events, and false-alarm rate.
- After shadow mode: site-specific alert usefulness with operator feedback.
- Never claim autonomous surge prevention without engineered control approval and field evidence.
