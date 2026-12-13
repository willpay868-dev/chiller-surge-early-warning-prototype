# Historian Data Request — Chiller Surge Early-Warning Validation

Status: draft template only. Not sent. Customize bracketed fields and get Will's approval before any outreach.

Subject: Read-only historian data request — chiller surge early-warning validation pilot

Hello [Name],

I'm William Chase, [role/company]. I'm validating a read-only chiller surge early-warning prototype that uses frozen-baseline SPC/EWMA drift detection across discharge temperature, condenser pressure, motor current, and vibration, with fail-closed data-quality checks and human-approved response staging. It does not write setpoints or command equipment.

To backtest it honestly, I'm requesting a read-only historian export for [chiller ID/site] covering [date range], ideally including normal operation and any surge, near-surge, trip, or maintenance events.

Requested points, with point IDs, engineering units, quality flags, and sample interval:
- Discharge temperature/pressure; condenser and evaporator pressure/temperature; lift if calculated
- Motor current/%RLA, guide-vane position or VSD speed, run status, operating mode
- Chilled-water supply/return temperature and flow; condenser-water supply/return temperature and flow
- Cooling-tower fan/pump status, approach temperatures, oil pressure/temperature, vibration where available
- Alarm/event log: surge, near-surge, trips, maintenance, sensor replacements, operator actions

Helpful context if available: chiller OEM/model, refrigerant, compressor map or OEM surge guidance, and the site sequence of operations.

How the data would be used: offline backtesting only, thresholds fixed before scoring held-out events, results reported as lead-time distribution, missed events, and false alerts per week. No control integration and no operational alerting without a separate site-approved shadow-mode phase.

I'm happy to sign an NDA, work with anonymized point names, and share the validation report with your team.

Thank you,
William Chase
[phone] · [email]
