# Runbook

First, for any alert: open the dashboard and note when it started, and whether anything was deployed or changed just before.

## TaskapiDown

Prometheus cannot reach the app.

1. `docker compose ps -a app`: is it running?
2. `docker compose logs --tail 50 app`: why did it stop?
3. Start it: `docker compose up -d app`

## DatabaseDown

PostgreSQL is not accepting connections. The app stays alive and answers 503.

1. `docker compose ps -a db`
2. `docker compose logs --tail 50 db`: look for disk, memory or startup errors.
3. Start it: `docker compose up -d db`. The app reconnects by itself.

## DatabaseMetricsMissing

The exporter is not answering, so `DatabaseDown` cannot fire. Check the database by hand, then the exporter:

1. `docker compose exec db pg_isready -U taskapi`
2. `docker compose logs --tail 50 postgres-exporter`

## HighErrorRate

More than 5% of requests fail.

1. Is `HighLatency` firing too? If so, requests are probably timing out. Go to [HighLatency](#highlatency).
2. Read the "App errors" panel. `OperationalError` points to the database.

## HighLatency

The slowest 5% of requests take over a second. If latency sits near five seconds, queries are hitting the app's five-second limit, and something is blocking them.

1. Find who is blocking whom:
   ```bash
   docker compose exec db psql -U taskapi -c "
     SELECT pid, pg_blocking_pids(pid) AS blocked_by, state, now() - xact_start AS running_for, left(query, 60) AS query
     FROM pg_stat_activity WHERE datname = 'taskapi' ORDER BY xact_start;"
   ```
2. Look at the `pid` listed under `blocked_by`. Make sure it is safe to stop.
3. Stop it: `docker compose exec db psql -U taskapi -c "SELECT pg_terminate_backend(PID);"`
