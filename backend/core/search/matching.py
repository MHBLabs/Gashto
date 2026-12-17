"""Conservative name blocking, geographic matching and review decisions."""
import math
import re
import unicodedata
from collections import defaultdict
from difflib import SequenceMatcher

from .models import LocationSource

Decision = LocationSource.Decision
TRANSLATE = str.maketrans("يىك٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "ییک01234567890123456789")
CATEGORIES = {
    "کافه": "کافه‌ها", "cafe": "کافه‌ها", "coffee shop": "کافه‌ها", "cafes": "کافه‌ها",
    "restaurants": "رستوران‌ها", "رستوران": "رستوران‌ها", "restaurant": "رستوران‌ها",
    "فضای ورزشی": "ورزش", "sports complex": "ورزش", "amusement parks": "شهربازی‌ها",
    "پارک": "پارک‌ها و فضاهای سبز", "parks": "پارک‌ها و فضاهای سبز",
    "park": "پارک‌ها و فضاهای سبز", "shopping mall": "مراکز خرید و تفریحات شبانه",
    "مرکز خرید": "مراکز خرید و تفریحات شبانه", "museum": "موزه", "hotel": "هتل",
    "مکان تفریحی": "مجموعه‌های تفریحی",
}


def normalize(value):
    text = unicodedata.normalize("NFKC", str(value or "")).translate(TRANSLATE).casefold()
    return " ".join(re.sub(r"[^\w]+", " ", text).split())


def normalize_phone(value):
    raw = re.sub(r"[\s().\-\u200c\u200f]+", "", str(value or "").translate(TRANSLATE))
    if raw.startswith("00"):
        raw = "+" + raw[2:]
    if re.fullmatch(r"0[1-9]\d{9}", raw):
        raw = "+98" + raw[1:]
    if re.fullmatch(r"\+[1-9]\d{7,14}", raw):
        return raw
    return ""


def coordinates(data):
    lat, lng = data.get("latitude"), data.get("longitude")
    if lat in (None, "") and lng in (None, ""):
        return None
    try:
        lat = float(str(lat).translate(TRANSLATE))
        lng = float(str(lng).translate(TRANSLATE))
    except (TypeError, ValueError):
        return False
    if not (-90 <= lat <= 90 and -180 <= lng <= 180) or (lat == 0 and lng == 0):
        return False
    return lat, lng


def distance(a, b):
    if not a or not b:
        return None
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    angle = (math.sin((lat2 - lat1) / 2) ** 2 +
             math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 12742000 * math.asin(min(1, math.sqrt(angle)))


def normalized(data):
    address = normalize(data.get("address"))
    city = normalize(data.get("city"))
    if not city and (re.search(r"(?:^| )تهران(?: |$)", address) or
                     re.search(r"\btehran\b(?! province)", address)):
        city = "تهران"
    if city == "tehran":
        city = "تهران"
    kind = normalize(data.get("category")).split(" in ")[0]
    sub = normalize(data.get("subcategory"))
    return {
        "name": normalize(data.get("name")), "address": address, "city": city,
        "phone": normalize_phone(data.get("phone")), "coords": coordinates(data),
        "category": CATEGORIES.get(sub) or CATEGORIES.get(kind) or kind,
        "subcategory": sub if sub not in CATEGORIES else "",
    }


def classify(source, data, key):
    if not key["name"] or not key["address"] or key["coords"] is False:
        return Decision.INVALID, "missing name/address or invalid coordinates"
    if source == "Gashto_2" and re.search(r"شماره [0-9]+ تهران$", key["name"]):
        return Decision.SYNTHETIC, "randomly generated numbered record"
    if source.startswith("Gashto_MVP") and key["phone"].startswith("+1555"):
        return Decision.SYNTHETIC, "seed data with fictitious phone"
    if re.search(r"\b(?:test|تست|آزمایشی)\b", key["name"] + " " + key["category"]):
        return Decision.SYNTHETIC, "test marker"
    if source.startswith("Gashto_MVP") and data.get("moderation_status") != "APPROVED":
        return Decision.REVIEW, "pending or rejected at source"
    return None, ""


def similar(a, b):
    return SequenceMatcher(None, a[:256], b[:256], autojunk=False).ratio() if a and b else 0


def compare(a, b):
    """Never use name-only, a generic street or a shared switchboard as proof."""
    name = a["name"] == b["name"]
    phone = bool(a["phone"]) and a["phone"] == b["phone"]
    metres = distance(a["coords"], b["coords"])
    near = metres is not None and metres <= 35
    exact = a["address"] == b["address"]
    if not name and not phone and not near:
        return None
    if ((a["city"] and b["city"] and a["city"] != b["city"]) or
            (metres is not None and metres > 120) or
            (a["phone"] and b["phone"] and not phone)):
        return "conflict" if name or phone else None
    address = exact or similar(a["address"], b["address"]) >= 0.9
    if name and ((near and (address or phone)) or (phone and address)):
        return "match"
    if phone and near and address and similar(a["name"], b["name"]) >= 0.94:
        return "match"
    if name or phone or (near and similar(a["name"], b["name"]) >= 0.75):
        return "ambiguous"
    return None


class Candidates:
    """Blocking keeps the duplicate scan subquadratic for large map exports."""
    def __init__(self):
        self.by_key = defaultdict(dict)

    @staticmethod
    def keys(key, neighbors):
        yield ("name", key["name"])
        if key["phone"]:
            yield ("phone", key["phone"])
        if key["coords"]:
            x, y = [math.floor(v * 1000) for v in key["coords"]]
            delta = range(-1, 2) if neighbors else [0]
            for i in delta:
                for j in delta:
                    yield ("point", x + i, y + j)

    def add(self, row, key):
        for index in self.keys(key, False):
            self.by_key[index][(row.source, row.source_id)] = row, key

    def find(self, key):
        candidates = {}
        for index in self.keys(key, True):
            candidates.update(self.by_key.get(index, {}))
        matches = []
        reason = "unverified export"
        for row, other in candidates.values():
            result = compare(key, other)
            if result == "match":
                matches.append(row)
            elif result:
                reason = result
        if len(matches) == 1:
            return matches[0], "corroborated identity"
        return None, "multiple possible matches" if matches else reason
