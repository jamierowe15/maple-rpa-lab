# INC-XXXX: <one-line title, e.g. "Performer stopped: core banking unavailable">

| Field | Value |
|---|---|
| Severity | P1 / P2 / P3 (customer impact? SLA?) |
| Status | Open / Mitigated / Resolved |
| Detected | YYYY-MM-DD HH:MM ET, by (alert / daily check / user) |
| Resolved | YYYY-MM-DD HH:MM ET |
| Owner | |

## Impact
* Items affected: __ Failed (Application), __ still New, __ Abandoned
* Customers affected / half-processed (check the audit trail per ApplicationId): __
* SLA impact: __

## Timeline (ET)
| Time | Event |
|---|---|
| | First failure in the logs |
| | Alert / detection |
| | Status update 1 sent to: |
| | Cause identified |
| | Fix / workaround applied |
| | Failed items retried |
| | Verification (`verify.cmd`) |

## Communication
Status update text (who, what is affected, what we're doing, next update time):

## Root cause
What actually broke, and why the robot behaved as it did (e.g. 5xx → system exception → retries → circuit breaker stopped the job after 3).

## Resolution and recovery

## Prevention / lessons learned
| Action | Owner | Due |
|---|---|---|
| e.g. Orchestrator alert on Performer faulted → email | | |
| e.g. Health check `/health` in InitAllApplications to fail fast | | |
