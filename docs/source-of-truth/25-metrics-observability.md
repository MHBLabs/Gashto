# 25 · Metrics & Observability

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](24-technical-debt.md) · [Next](26-development-governance.md)

[Monitoring Compose](../../compose.monitor.yaml) adds an observer, Prometheus, Alertmanager and Grafana. Inspect [scrape configuration](../../infrastructure/monitoring/prometheus/prometheus.yml), [rules](../../infrastructure/monitoring/prometheus/rules.yml), [dashboard](../../infrastructure/monitoring/dashboards/gashto.json) and [operating notes](../MONITORING.md).

| Signal | First investigation |
|---|---|
| TargetDown, DependencyDown, ObserverStalled | Identify the failing target and compare service health with scrape freshness |
| HighErrorRate, SlowAPI, PostgresBusy | Compare error ratio, latency percentiles and open connections with the same workload |
| QueueBacklog, DeliveryFailed | Inspect scheduler, worker and provider outcomes without logging payloads |
| BackupLate | Check the last complete marker and rehearse a restore |

The [local receiver](../../infrastructure/monitoring/alertmanager.yml) does not establish off-host paging. Grafana was stopped during inspection. Historical load measurements are environment-specific.

## Proposed pilot metrics

Measure weekly by pilot cohort. Exclude synthetic traffic and document sample sizes. No numerical target or analytics deployment is assumed.

| Measure | Numerator / denominator |
|---|---|
| Search success | Searches followed by a detail view in the session / searches |
| Empty result rate | Searches returning zero results / searches |
| Activation | New members who save or create a plan within 24 hours / new members with a full observation window |
| Completion | Completed bookings / bookings with start times in the elapsed cohort window |
| Day-seven return | Members active on day seven / members with seven days of follow-up |

Report unresolved bookings separately. Avoid raw queries, contacts, free text and precise coordinates in telemetry. Define retention and consent before collecting events.
