"""Internal dependency probes and local Alertmanager delivery log."""
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.request import urlopen

import psycopg
import redis
from prometheus_client import Gauge, start_http_server

health = Gauge("gashto_service_up", "Last successful probe (1=yes)", ["service"])
connections = Gauge("gashto_pg_connection_ratio", "Used PostgreSQL slots / maximum")
memory = Gauge("gashto_redis_bytes", "Redis allocated bytes")
queue = Gauge("gashto_queue_depth", "Pending Celery jobs")
backup = Gauge("gashto_backup_timestamp_seconds", "Last completed backup")
heartbeat = Gauge("gashto_probe_timestamp_seconds", "Last completed round of probes")


def probe():
    with psycopg.connect(connect_timeout=3, options="-c statement_timeout=2500") as db:
        connections.set(db.execute(
            "SELECT count(*)::float / current_setting('max_connections')::int "
            "FROM pg_stat_activity WHERE backend_type = 'client backend'"
        ).fetchone()[0])


def cache_probe():
    with redis.Redis(host="redis", password=os.environ["REDIS_KEY"],
                     socket_timeout=2, socket_connect_timeout=2) as client:
        memory.set(client.info("memory")["used_memory"])
        queue.set(client.llen("celery"))
    with redis.Redis(host="redis", password=os.environ["REDIS_KEY"], db=1,
                     socket_timeout=2, socket_connect_timeout=2) as client:
        for job in ("expire_reservations", "dispatch_notifications"):
            health.labels(job).set(client.exists(":1:job-" + job))


def frontend():
    with urlopen("http://frontend:8080/", timeout=3) as response:
        return response.read(1)


class Delivery(BaseHTTPRequestHandler):
    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0))
        if self.path != "/alerts" or not 0 < size <= 262144:
            return self.send_error(400)
        for alert in json.loads(self.rfile.read(size))["alerts"]:
            labels = alert["labels"]
            print(json.dumps({"state": alert["status"], "alert": labels.get("alertname"),
                              "target": labels.get("service") or labels.get("job"),
                              "at": time.time()}), flush=True)
        self.send_response(204)
        self.end_headers()


if __name__ == "__main__":
    start_http_server(9100)
    server = ThreadingHTTPServer(("", 9101), Delivery)
    Thread(target=server.serve_forever, daemon=True).start()
    while True:
        for name, check in (("postgres", probe), ("redis", cache_probe), ("frontend", frontend)):
            try:
                check()
                health.labels(name).set(1)
            except Exception as exc:
                print(name, type(exc).__name__)
                health.labels(name).set(0)
        marker = Path("/status/last_success")
        backup.set(marker.stat().st_mtime if marker.exists() else 0)
        heartbeat.set_to_current_time()
        time.sleep(10)
