# Enterprise API Reliability Lab

A reproducible observability lab for a synthetic enterprise REST API. It demonstrates how application support teams can establish a baseline, monitor requests and latency, recognize a degraded service, and investigate an incident. No employer systems, credentials, customer records or proprietary workflows are used.

## Architecture

```mermaid
flowchart LR
    T[Local traffic generator] --> A[FastAPI: catalog, orders, accounts]
    A --> L[Structured stdout logs]
    P[Prometheus] -->|Scrape /metrics| A
    G[Grafana] -->|PromQL| P
    P -->|Alert rules| M[Alertmanager]
```

## Quick start

Install Docker Desktop or Docker Engine with Compose, and Python 3.10+ for the traffic script. In this directory:

```bash
docker compose up --build -d
python scripts/generate_traffic.py --seconds 90 --rate 8
```

| Interface | Local URL |
| --- | --- |
| API and Swagger documentation | http://localhost:8000/docs |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |
| Alertmanager | http://localhost:9093 |

Grafana login: `admin` / `local-lab-only`. Open **Dashboards → Reliability Lab → Enterprise API Reliability**. The example password is for a localhost-only throwaway lab; never use these settings for a public deployment. Prometheus needs at least two scrapes and traffic before rate queries show meaningful results.

## Demo: incident investigation

1. Generate baseline traffic for 90 seconds (above).
2. Run `python scripts/generate_traffic.py --mode error --seconds 120 --rate 10`.
3. Watch Orders 5xx rate rise and the ElevatedErrorRate alert eventually fire (allow for its 30-second hold and the one-minute rate window).
4. Inspect `docker compose logs --tail=100 api` for structured request logs with status, route, duration, and request ID.
5. Generate normal traffic for 120 seconds to let the error window clear and verify recovery.
6. Repeat with `--mode slow` to demonstrate HighP95Latency. Use `docker compose stop api` and `docker compose start api` to test scrape availability.

Alerts are visible in Prometheus and Alertmanager; no email, PagerDuty or external notifications are configured. Use the [incident runbook](docs/incident_runbook.md) to document the evidence.

Stop with `docker compose down` (add `-v` to delete local metrics and dashboard storage).

## Local API and tests without Docker

```bash
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal run the traffic generator and open http://localhost:8000/metrics. GitHub Actions runs tests and validates Compose and Prometheus alert rules on push/PR.

## Technical choices

- FastAPI generates bounded synthetic request scenarios. Only three fixed routes are measured; UUIDs are in logs, never metric labels.
- A thread-safe custom counter/histogram exporter implements Prometheus text exposition to demonstrate instrumentation fundamentals. Use the standard Prometheus client library for a production system.
- Request rate, error rate, and histogram-estimated P95 latency are derived from counters; `up` measures scrape availability, not an end-user SLA.
- Grafana uses a provisioned eight-panel dashboard. Prometheus rules detect scrape failure, >10% error rate, and P95 >500 ms with minimum traffic gates.
- Logs are available through Docker Compose; centralized log collection, persistent service data, distributed tracing, auth, and notification integrations are future work.

## Portfolio walkthrough

Capture a screenshot of the dashboard during normal traffic and during the simulated incident, and record the observed alert/recovery times in the runbook. Be ready to explain why percentiles, a minimum traffic threshold, and bounded metric labels matter. This is a synthetic lab, not a claim of production deployment or real performance improvements.

## Local Incident Simulation Results

The monitoring platform was deployed locally using
Docker Compose and tested across three traffic scenarios.

| Phase | Total Requests | Successful | Failed | Error Rate |
|---|---:|---:|---:|---:|
| Baseline | 720 | 720 | 0 | 0% |
| Simulated Incident | 1200 | 921 | 279 | 23.25% |
| Recovery | 1200 | 1200 | 0 | 0% |

### Key Findings

- Processed 3,120 simulated API requests.
- Identified intermittent HTTP 503 errors affecting the Orders API through structured application logs.
- Observed successful responses from the Accounts and Catalog services during the simulated incident.
- Achieved a 100% request success rate during the recovery scenario.

All four Docker containers started successfully.
These results represent a controlled synthetic
incident simulation, not a real production outage.


## Grafana Dashboard

The dashboard visualizes application traffic,
response latency, simulated errors, and recovery.

![Grafana Monitoring Dashboard](docs/screenshots/grafana-dashboard.png)


## Automated Incident Detection

Prometheus successfully triggered the ElevatedErrorRate
alert during the simulated application incident.
The API availability and high-latency alerts remained
inactive.

![Prometheus Firing Alert](docs/screenshots/prometheus-alert.png)


## Interactive Demo

[Launch the Enterprise API Reliability Demo](https://chrispcwaves.github.io/enterprise-application-monitoring/)

Explore the recorded baseline, incident, and recovery
scenarios using actual synthetic test results.

