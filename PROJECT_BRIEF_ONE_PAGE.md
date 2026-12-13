# Chiller Surge Early-Warning Prototype — Project Brief

**William K. Chase** · Simulated prototype · Historian validation pending

## Problem
Centrifugal chiller surge can damage compressors and disrupt cooling. Conventional alarms often trip at the event. The opportunity is detecting sustained drift — rising lift, discharge temperature, condenser pressure, motor current, and vibration — early enough for an operator to inspect tower, pumps, strainers, flow, approach, and charge/metering indicators before instability.

## What was built
- Frozen healthy baseline; control limits do not chase degradation.
- EWMA + CUSUM drift detection across discharge temperature, condenser pressure, motor current (%RLA), and vibration.
- Multi-parameter agreement and 30-minute persistence before alert escalation.
- Read-only ingestion design with point ID, timestamp, unit, and quality flag; missing, stale, bad-quality, or wrong-unit data returns **INSUFFICIENT_DATA**, never Normal.
- Human-gated response staging: checklist and draft work order only, with no setpoint writes by design.

## Verified simulation result
Seeded scenario: degradation begins minute 3,720; simulated surge minute 4,420. Watch at 3,931, **Early Warning at 3,970 (450 minutes / 7.5 hours lead)**, Critical at 4,054, zero false-alert minutes before degradation in that run. **12/12 tests pass**, including missing, stale, and wrong-unit failure cases.

## What is not claimed
No field deployment, no production readiness, no autonomous surge prevention, and no validated lead time. Simulation performance does not transfer to a real plant without evidence.

## Validation path
1. Offline historian backtest with thresholds fixed before held-out scoring; report lead-time median/range, missed events, and false alerts per week.
2. Read-only shadow mode: alerts to a review log first, operator feedback weekly, exit criteria agreed with site/OEM.
3. Operational alerting only after site acceptance. Control integration would be a separate engineered project.

## Interview line
"I built a simulated chiller-surge early-warning prototype with frozen-baseline EWMA/CUSUM drift detection, fail-closed data-quality gating, and human-approved response staging. It warns 450 minutes ahead in simulation; the next step is historian backtesting, and I won't claim field performance until that evidence exists."
