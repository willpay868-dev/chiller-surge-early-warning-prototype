# Chiller Surge Early-Warning System — Corrected Spec

Status: simulated prototype. Not validated on plant data. No autonomous equipment control.

## Honest audit of the pasted architecture
Keep:
- Four-stage pipeline separation: ingest, analyze, estimate, respond.
- Additional points worth adding when real data exists: evaporator pressure/temperature, lift, oil pressure, approach temperatures, guide-vane position, chilled/condenser-water flow and temperatures, tower/pump status.
- Streaming/no-look-ahead requirement.
- Frozen baseline, EWMA, persistence, and multi-parameter agreement from the corrected prototype.

Correct or remove:
- The pasted detection example crosses Critical only at the surge index, so it demonstrates detection at the event, not early warning. Its index also does not match the chart's visible surge point.
- Rolling-window SPC can absorb degradation into the baseline. Use frozen, operating-mode-aware baselines.
- Linear extrapolation to "minutes until surge" is not credible without a compressor map/surge boundary, load/lift context, uncertainty interval, and backtesting.
- Automated load reduction, tower-fan changes, and bypass opening are control actions. They require OEM limits, site sequence-of-operations approval, cybersecurity review, fail-safe design, and operator authorization. This prototype stages recommendations only.
- "Production-grade" is not supported by a seeded simulation. Production requires historian validation, sensor QA, alarm rationalization, deployment monitoring, and site acceptance.
- Quarterly baseline retraining must never silently absorb a fault. Baseline changes require reviewed healthy periods, versioning, approval, and rollback.

## Corrected architecture
1. **Ingest agent (read-only):** BACnet/IP, BACnet/SC, OPC UA, Modbus, or historian export, depending on the site. Timestamp, unit, quality flag, and source point ID are mandatory. Missing/stale/bad-quality data fails closed to "insufficient data," never to Normal.
2. **SPC agent (deterministic):** frozen baseline by operating mode/load bin; EWMA and CUSUM drift; Western Electric-style rules only where statistically appropriate for autocorrelated trend data; residual checks against expected lift/load behavior.
3. **Risk agent (deterministic first):** multi-parameter agreement, persistence, rate-of-change, and variance signature. Output is Watch / Early Warning / Critical risk with contributing factors and data-quality state. Any time-to-surge estimate must be a range with stated assumptions, or omitted.
4. **Response agent (human-gated):** stages an operator checklist and draft work order — verify tower/pumps/strainers, condenser-water flow, approach, charge/metering indicators, sensor validity, and OEM surge guidance. It does not write setpoints or command equipment.

## Validation gate before any deployment claim
- Backtest on held-out real surge/near-surge events and long normal periods.
- Report lead-time distribution, sensitivity, missed events, false alarms per week, and alert burden by shift.
- Test sensor dropout, frozen values, unit errors, clock drift, and operating-mode changes.
- Alarm rationalization with operators; documented response procedure per level.
- Read-only shadow mode first. Control integration, if ever pursued, is a separate engineered project with OEM/site approval.

## Portfolio-safe description
"Simulated chiller-surge early-warning prototype: read-only trend ingestion design, frozen-baseline EWMA/SPC drift detection, multi-parameter persistence-gated alerts, and a human-approved response checklist. Seeded scenario produced Early Warning 450 minutes before simulated surge with no pre-degradation false alerts; real historian validation is still required."
