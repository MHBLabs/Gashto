"""Only enabled under the monitored Gunicorn configuration."""
from pathlib import Path
from time import perf_counter

from django.http import HttpResponse
from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest, multiprocess
from prometheus_client.exposition import CONTENT_TYPE_LATEST
from prometheus_client.core import CounterMetricFamily, GaugeMetricFamily

requests = Counter("gashto_http_requests", "Django responses", ["view", "status"])
duration = Histogram("gashto_http_duration_seconds", "Django handling time", ["view"],
                     buckets=(.005, .01, .025, .05, .1, .2, .3, .5, 1, 2, 5, 10))


class ContainerStats:
    """Container-wide values, read once per scrape on cgroup v2."""
    def collect(self):
        root = Path("/sys/fs/cgroup")
        try:
            memory = int((root / "memory.current").read_text())
            cpu = dict(line.split() for line in (root / "cpu.stat").read_text().splitlines())
            seconds = int(cpu["usage_usec"]) / 1e6
        except (OSError, ValueError, KeyError):
            return
        yield GaugeMetricFamily("gashto_api_memory_bytes", "API cgroup memory", value=memory)
        yield CounterMetricFamily("gashto_api_cpu_seconds", "API cgroup CPU", value=seconds)


def observe(get_response):
    def handle(request):
        if request.path == "/metrics":
            registry = CollectorRegistry()
            multiprocess.MultiProcessCollector(registry)
            registry.register(ContainerStats())
            return HttpResponse(generate_latest(registry), content_type=CONTENT_TYPE_LATEST)
        start = perf_counter()
        response = get_response(request)
        match = request.resolver_match
        view = (match.view_name if match else None) or "unmatched"
        duration.labels(view).observe(perf_counter() - start)
        requests.labels(view, response.status_code).inc()
        return response
    return handle
