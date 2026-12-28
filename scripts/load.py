#!/usr/bin/env python3
"""Sends steady traffic to the app so the graphs have something to show.
Uses only the standard library. Stop it with Ctrl+C."""

import argparse
import json
import threading
import time
import urllib.error
import urllib.request
from collections import Counter

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--url", default="http://localhost:8000")
parser.add_argument("--workers", type=int, default=4)
parser.add_argument("--seconds", type=int, default=0, help="0 means run until stopped")
args = parser.parse_args()

results = Counter()
stop = threading.Event()


def call(method, path, payload=None):
    body = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        args.url + path, body, {"Content-Type": "application/json"}, method=method
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            results[response.status] += 1
            return json.loads(response.read() or "null")
    except urllib.error.HTTPError as error:
        results[error.code] += 1
    except OSError:
        results["no answer"] += 1
    return None


def worker():
    while not stop.is_set():
        task = call("POST", "/api/tasks", {"title": "load test"})
        call("GET", "/api/tasks")
        if task:
            call("DELETE", f"/api/tasks/{task['id']}")
        stop.wait(0.5)


for _ in range(args.workers):
    threading.Thread(target=worker, daemon=True).start()

started = time.time()
try:
    while not args.seconds or time.time() - started < args.seconds:
        time.sleep(5)
        print(time.strftime("%H:%M:%S"), dict(results), flush=True)
        results.clear()
except KeyboardInterrupt:
    pass
stop.set()
