# Incident response runbook: simulated Orders degradation

**Trigger:** ElevatedErrorRate or HighP95Latency; validate in Prometheus. All evidence is from synthetic traffic.

1. Confirm scrape health and check whether other routes are affected.
2. Compare traffic, error rate, and P95 latency in Grafana over the last 15 minutes.
3. Inspect JSON request logs: `docker compose logs --tail=100 api`. Correlate status, route and duration. Do not use request IDs as metric labels.
4. Identify whether the scenario generator is injecting errors/latency; stop fault traffic.
5. Run baseline traffic for two minutes and confirm normal responses. Verify alerts transition to inactive/resolved after the lookback window clears.
6. Record actual observations below. Do not fill with hypothetical measurements.

| Evidence | Observed value |
| --- | --- |
| Start/end time and alert name | |
| Affected routes | |
| Baseline and degraded error rate/P95 | |
| Example log request ID | |
| Recovery verification | |

For ApiUnavailable, inspect `docker compose ps`, container logs, then restart the API if stopped. Check Prometheus targets and test /health. A healthy scrape alone does not prove all client requests succeed.
