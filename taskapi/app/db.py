"""Database access. Tables are created on first use, so the app can start
before the database is ready and report "not ready" instead of crashing."""

import threading

from sqlalchemy import Boolean, Column, Integer, MetaData, String, Table, create_engine, text
from sqlalchemy.engine import make_url

metadata = MetaData()

tasks = Table(
    "tasks",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("title", String(200), nullable=False),
    Column("done", Boolean, nullable=False, default=False),
)


class Database:
    def __init__(self, url):
        options = {}
        if make_url(url).get_backend_name() == "postgresql":
            # Fail fast: a slow database must not hold request threads forever.
            options = {
                "pool_pre_ping": True,
                "pool_timeout": 5,
                "connect_args": {"connect_timeout": 3, "options": "-c statement_timeout=5000"},
            }
        self.engine = create_engine(url, **options)
        self._ready = False
        self._lock = threading.Lock()

    def _ensure_schema(self):
        if self._ready:
            return
        with self._lock:
            if not self._ready:
                metadata.create_all(self.engine)
                self._ready = True

    def begin(self):
        self._ensure_schema()
        return self.engine.begin()

    def ping(self):
        with self.begin() as conn:
            conn.execute(text("SELECT 1"))
