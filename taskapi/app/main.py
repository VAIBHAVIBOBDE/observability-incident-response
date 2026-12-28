"""Task API: a small service that gives the pipeline something real to ship."""

import json
import logging
import sys
import time

from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Histogram, generate_latest
from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import SQLAlchemyError

from app.config import APP_VERSION, database_url
from app.db import Database, tasks

QUIET_PATHS = {"/healthz", "/readyz", "/metrics"}


class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {
            "time": self.formatTime(record),
            "level": record.levelname.lower(),
            "message": record.getMessage(),
            **getattr(record, "fields", {}),
        }
        return json.dumps(entry)


def build_logger():
    logger = logging.getLogger("taskapi")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


def clean_title(payload):
    title = payload.get("title") if isinstance(payload, dict) else None
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 200:
        return None
    return title.strip()


def create_app(url=None):
    app = Flask(__name__)
    db = Database(url or database_url())
    log = build_logger()

    registry = CollectorRegistry()
    requests_total = Counter(
        "http_requests_total", "HTTP requests", ["method", "route", "status"], registry=registry
    )
    request_seconds = Histogram(
        "http_request_duration_seconds", "HTTP request duration", ["method", "route"], registry=registry
    )

    @app.before_request
    def start_timer():
        g.start = time.perf_counter()

    @app.after_request
    def record(response):
        elapsed = time.perf_counter() - g.start
        # Use the route pattern, not the raw path, to keep label values bounded.
        route = request.url_rule.rule if request.url_rule else "unmatched"
        if request.path not in QUIET_PATHS:
            requests_total.labels(request.method, route, response.status_code).inc()
            request_seconds.labels(request.method, route).observe(elapsed)
            level = logging.ERROR if response.status_code >= 500 else logging.INFO
            log.log(
                level,
                "request",
                extra={
                    "fields": {
                        "method": request.method,
                        "path": request.path,
                        "status": response.status_code,
                        "duration_ms": round(elapsed * 1000, 1),
                    }
                },
            )
        return response

    @app.errorhandler(SQLAlchemyError)
    def database_error(error):
        log.error("database error", extra={"fields": {"error": type(error).__name__}})
        return jsonify(error="database unavailable"), 503

    @app.get("/")
    def index():
        return jsonify(service="taskapi", version=APP_VERSION)

    @app.get("/healthz")
    def healthz():
        """Liveness: the process is up. It does not check the database, because
        restarting the app cannot fix a database outage."""
        return jsonify(status="ok")

    @app.get("/readyz")
    def readyz():
        """Readiness: this copy can serve traffic."""
        db.ping()
        return jsonify(status="ready")

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(registry), content_type=CONTENT_TYPE_LATEST)

    @app.get("/api/tasks")
    def list_tasks():
        with db.begin() as conn:
            rows = conn.execute(select(tasks).order_by(tasks.c.id).limit(100)).mappings()
            return jsonify([dict(row) for row in rows])

    @app.post("/api/tasks")
    def create_task():
        title = clean_title(request.get_json(silent=True))
        if title is None:
            return jsonify(error="title must be 1 to 200 characters"), 400
        with db.begin() as conn:
            task_id = conn.execute(insert(tasks).values(title=title, done=False)).inserted_primary_key[0]
        return jsonify(id=task_id, title=title, done=False), 201

    @app.patch("/api/tasks/<int:task_id>")
    def update_task(task_id):
        payload = request.get_json(silent=True)
        done = payload.get("done") if isinstance(payload, dict) else None
        if not isinstance(done, bool):
            return jsonify(error="done must be true or false"), 400
        with db.begin() as conn:
            changed = conn.execute(update(tasks).where(tasks.c.id == task_id).values(done=done)).rowcount
        if not changed:
            return jsonify(error="task not found"), 404
        return jsonify(id=task_id, done=done)

    @app.delete("/api/tasks/<int:task_id>")
    def delete_task(task_id):
        with db.begin() as conn:
            removed = conn.execute(delete(tasks).where(tasks.c.id == task_id)).rowcount
        if not removed:
            return jsonify(error="task not found"), 404
        return "", 204

    return app
