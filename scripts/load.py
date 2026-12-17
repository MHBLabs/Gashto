"""Pipe into docker compose exec -T backend python - [clients] [rounds]."""
import collections
import http.client
import json
import math
import os
import sys
import time
from functools import partial
from concurrent.futures import ThreadPoolExecutor

gateway = "--gateway" in sys.argv
args = [arg for arg in sys.argv[1:] if arg != "--gateway"]
clients, rounds = map(int, args or ([6, 6] if gateway else [12, 20]))
paths = ["locations/", "locations/?q=%D9%BE%D8%A7%D8%B1%DA%A9", "categories/"]
if not (1 <= clients <= 64 and 1 <= rounds <= 45):
    sys.exit("Use 1-64 clients and 1-45 rounds")
if gateway and (rounds+1)*clients*len(paths) > 160:
    sys.exit("Reduce load to stay within the gateway's shared anonymous quota")


def session(i, cycles):
    samples = []
    ip = f"192.0.2.{i+1}"
    headers = {"Host": os.getenv("ALLOWED_HOSTS", "localhost").split(",")[0],
               "X-Real-IP": ip, "X-Forwarded-For": ip, "X-Forwarded-Proto": "https"}
    for j in range(cycles * len(paths)):
        path = paths[(i+j) % len(paths)]
        conn = http.client.HTTPConnection("frontend:8080" if gateway else "127.0.0.1:8000", timeout=10)
        start = time.perf_counter()
        try:
            conn.request("GET", "/api/search/" + path, headers=headers)
            response = conn.getresponse()
            body = response.read()
            ms = (time.perf_counter()-start)*1000
            status = str(response.status)
            if status == "200" and not isinstance(json.loads(body)["results"], list):
                status = "invalid"
        except Exception as error:
            status = type(error).__name__
            ms = (time.perf_counter()-start)*1000
        finally:
            conn.close()
        samples.append((path, ms, status))
    return samples


with ThreadPoolExecutor(clients) as pool:
    list(pool.map(partial(session, cycles=1), range(clients)))
    # Measure all requests including the first cycle after warm-up.
    start = time.perf_counter()
    rows = sum(pool.map(partial(session, cycles=rounds), range(clients)), [])
    elapsed = time.perf_counter()-start
print("requests", len(rows), "rps", round(len(rows)/elapsed, 2),
      "status", dict(collections.Counter(r[2] for r in rows)))
for key in ["all"] + paths:
    times = sorted(ms for path, ms, _ in rows if key in ("all", path))
    print(key, "p50/p95/p99 ms", *(round(times[math.ceil(p*len(times))-1], 1)
                                   for p in (.5, .95, .99)))
sys.exit(int(any(status != "200" for _, _, status in rows)))
