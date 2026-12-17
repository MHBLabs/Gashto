"""Verify the local Compose stack, including the actual Grafana datasource proxy."""
import base64
import json
import math
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def get(port, path, auth=False):
    request = Request(f"http://127.0.0.1:{port}{path}")
    if auth:
        password = (Path(__file__).resolve().parents[1] / ".private/grafana-password").read_text().strip()
        token = base64.b64encode(f"admin:{password}".encode()).decode()
        request.add_header("Authorization", "Basic " + token)
    with urlopen(request, timeout=8) as response:
        return json.load(response)


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


targets = get(9090, "/api/v1/targets")["data"]["activeTargets"]
healthy = {t["labels"]["job"] for t in targets if t["health"] == "up"}
print("Healthy targets", sorted(healthy))
require({"backend", "observer", "grafana", "prometheus", "alertmanager"} <= healthy,
        "Check /targets and wait for the next scrape")
rules = get(9090, "/api/v1/rules")["data"]["groups"]
checks = [r for g in rules if g["name"] == "gashto" for r in g["rules"]]
require(len(checks) >= 9 and all(r["health"] == "ok" for r in checks), "Rule evaluation failed")
print("Rules", len(checks), "firing", [r["name"] for r in checks if r["state"] == "firing"])
require(get(9090, "/api/v1/alertmanagers")["data"]["activeAlertmanagers"], "No Alertmanager")
require(get(9093, "/api/v2/status")["versionInfo"], "Alertmanager unavailable")
boards = get(3000, "/api/search?type=dash-db", True)
print("Dashboards", [b["title"] for b in boards])
board = get(3000, "/api/dashboards/uid/gashto-ops", True)["dashboard"]
require(len(board["panels"]) == 12, "Dashboard incomplete")
end = int(time.time())
for panel in board["panels"]:
    uid = panel["datasource"]["uid"]
    query = urlencode({"query": panel["targets"][0]["expr"], "start": end-7200,
                       "end": end, "step": 30})
    data = get(3000, f"/api/datasources/proxy/uid/{uid}/api/v1/query_range?" + query, True)
    require(data["status"] == "success", panel["title"])
    values = data["data"]["result"]
    points = sum(math.isfinite(float(value)) for series in values for _, value in series["values"])
    print(panel["title"], len(values), "series", points, "finite points")
    if panel["id"] != 10:
        require(points, "Missing " + panel["title"])
    if panel["id"] == 4:
        require(len(values) >= 5 and all(v["values"][-1][1] == "1" for v in values), "Probe failure")
