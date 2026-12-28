# Observability and Incident Response

Metrics, logs and tested alerts for a small API, plus scripts that break it so you can practise finding out why.

```mermaid
flowchart LR
  load[Load script] --> app[Task API]
  app --> db[(PostgreSQL)]
  app -- metrics --> prom[Prometheus]
  db -- metrics via exporter --> prom
  app -- logs via Alloy --> loki[Loki]
  prom -- alerts --> am[Alertmanager]
  prom --> graf[Grafana]
  loki --> graf
```

**Tools:** Prometheus, Alertmanager, Grafana, Loki, Alloy, PostgreSQL, Docker Compose, GitHub Actions

The app is the one from `gitops-cicd-pipeline`, copied here so this project runs alone.

## Start

Needs Docker and Python 3. Give Docker about 4 GB of memory. On Windows, use WSL2.

```bash
docker compose up -d --build
python3 scripts/load.py        # leave this running
```

| Page | Address |
|---|---|
| Dashboard | http://localhost:3000/d/taskapi |
| Alerts | http://localhost:9093 |
| Prometheus | http://localhost:9090 |

## Practise an incident

Use a second terminal. Wait two or three minutes after breaking something, and try to find the cause from the dashboard before opening the [runbook](docs/runbook.md).

| Drill | What you should see |
|---|---|
| `bash scripts/drill.sh app-down` | `TaskapiDown` |
| `bash scripts/drill.sh db-down` | `DatabaseDown`. The error alert is hidden, because it is only a symptom |
| `bash scripts/drill.sh db-lock` | `HighErrorRate` and `HighLatency`, while the app and database both look "up" |

Fix it by hand, or run `bash scripts/drill.sh recover`. Then copy [the template](docs/incident-template.md) and write a report.

## Design decisions

- **Alerts are about users first:** errors and slowness, not CPU.
- **Alert rules have unit tests,** including one proving that a short restart does not alert anyone.
- **Causes hide symptoms.** One outage should not send three alerts.
- **The monitoring survives the incident.** Reading table sizes waits for table locks, so with the exporter's default settings the database metrics disappear during `db-lock`. That collector is turned off here.
- **Bounded labels.** Metrics use `/api/tasks/<id>`, not each real path, so they cannot grow without limit.

## Run the checks

```bash
docker run --rm -v "$PWD/prometheus:/p:ro" --entrypoint promtool prom/prometheus:v3.17.0 test rules /p/rules_test.yml
```

## My incidents

Add a link to each report you write in `docs/`.

| Date | Drill | Time to detect | Time to recover | Report |
|---|---|---|---|---|
| | | | | |

## Clean up

```bash
docker compose down -v
```
