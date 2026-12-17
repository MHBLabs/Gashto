"""Create a development .env once without printing or overwriting secrets."""
from pathlib import Path
import secrets

root = Path(__file__).resolve().parents[1]
text = (root / ".env.example").read_text(encoding="utf-8")
for name in ("SECRET_KEY", "OTP_SECRET"):
    text = text.replace(name + "=\n", name + "=" + secrets.token_urlsafe(64) + "\n")
with (root / ".env").open("x", encoding="utf-8") as file:
    file.write(text)
