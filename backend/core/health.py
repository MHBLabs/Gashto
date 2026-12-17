import http.client
import os

client = http.client.HTTPConnection("127.0.0.1", 8000, timeout=4)
client.request("GET", "/api/search/categories/?page_size=1", headers={
    "Host": os.getenv("ALLOWED_HOSTS", "localhost").split(",")[0],
    "X-Forwarded-Proto": "https", "X-Real-IP": "127.0.0.1"})
if client.getresponse().status != 200:
    raise SystemExit(1)
