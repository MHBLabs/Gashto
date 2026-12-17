"""Generate independent Docker credentials locally, once."""
from pathlib import Path
import secrets

path = Path(__file__).resolve().parents[1] / ".env"
values = dict(line.split("=", 1) for line in path.read_text(encoding="utf-8").splitlines()
              if "=" in line and not line.startswith("#")) if path.exists() else {}
with path.open("a", encoding="utf-8") as out:
    for key in ("SECRET_KEY", "OTP_SECRET", "DB_APP_KEY", "DB_ROOT_KEY", "REDIS_KEY"):
        if not values.get(key):
            out.write(f"\n{key}={secrets.token_hex(40)}\n")
