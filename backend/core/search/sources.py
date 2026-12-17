"""Read the legacy exports as data. No Django imports, source Python or URLs are executed."""
import re
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from zipfile import ZipFile

from django.core.management.base import CommandError


@contextmanager
def source_db(path: Path):
    # An immutable connection neither creates journals nor writes SQLite sidecar files.
    if not path.is_file() or any(Path(str(path) + suffix).exists() for suffix in ("-wal", "-journal")):
        raise CommandError(f"Missing database or active journal in {path.parent.name}. Use a closed snapshot.")
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.row_factory = sqlite3.Row
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise CommandError(f"Source integrity check failed in {path.parent.name}.")
        yield db


def maps(path):
    # Engine decodes typed cells. Never follow hyperlinks, formulas, embedded objects or VBA.
    from openpyxl import load_workbook
    from openpyxl.xml import DEFUSEDXML
    if not DEFUSEDXML:
        raise CommandError("Install defusedxml before reading spreadsheet data.")
    with ZipFile(path) as archive:
        if sum(item.file_size for item in archive.infolist()) > 64 * 1024**2:
            raise CommandError("Map archive exceeds the decompression limit.")
    workbook = load_workbook(path, read_only=True, keep_links=False, data_only=False)
    try:
        for sheet in workbook.worksheets:
            if (sheet.max_column or 0) > 40 or (sheet.max_row or 0) > 50000:
                raise CommandError("Map sheet exceeds the size limit.")
            rows = iter(sheet)
            headings = [cell.value for cell in next(rows, [])]
            columns = {"businessName": "name", "businessType": "category", "address": "address",
                       "phone": "phone", "latitude": "latitude", "longitude": "longitude"}
            if not columns.keys() <= set(headings) or len(set(headings)) != len(headings):
                raise CommandError("Missing or repeated map column headings.")
            for number, cells in enumerate(rows, 2):
                if not any(cell.value is not None for cell in cells):
                    continue
                if any(cell.data_type in ("f", "e") for cell in cells):
                    raise CommandError("Map export contains formula or error cells. Supply a values-only export.")
                row = {columns[key]: cell.value for key, cell in zip(headings, cells) if key in columns}
                if any(not isinstance(value, (str, float, int, type(None))) for value in row.values()):
                    raise CommandError("Unsupported map cell type.")
                yield f"{sheet.title}:{number}", row
    finally:
        workbook.close()


def source_records(root, totals):
    """Fixed allowlists avoid importing accounts, credentials, personal ownership and ratings."""
    with source_db(root / "Gashto_2/backend/gashto_backend/db.sqlite3") as db:
        for row in db.execute("""
            SELECT l.id, l.name, l.address, l.description, l.price_range_min, l.price_range_max,
                   c.name category, s.name subcategory, l.approved
            FROM core_location l
            LEFT JOIN core_category c ON c.id=l.category_id
            LEFT JOIN core_subcategory s ON s.id=l.subcategory_id AND s.category_id=c.id
            ORDER BY l.id"""):
            data = dict(row)
            yield "Gashto_2", str(data.pop("id")), data

    for source in ("Gashto_MVP", "Gashto_MVP_V1"):
        with source_db(root / source / "backend/db.sqlite3") as db:
            for row in db.execute("""
                SELECT id, name, address, description, lat latitude, lng longitude, phone,
                       website, min_cost price_range_min, max_cost price_range_max,
                       is_verified, moderation_status FROM places_place ORDER BY id"""):
                data = dict(row)
                categories = [dict(item) for item in db.execute("""
                    SELECT c.name category, s.name subcategory
                    FROM places_place_categories link
                    JOIN places_subcategory s ON s.id=link.subcategory_id
                    JOIN places_category c ON c.id=s.parent_id
                    WHERE link.place_id=? ORDER BY s.id""", [row["id"]])]
                data["categories"] = categories
                if len(categories) == 1:
                    data.update(categories[0])
                yield source, str(data.pop("id")), data

    for source, relative in (("Gashto_3_cursor", "Gashto_3_cursor/db.sqlite3"),
                             ("Gashto", "Gashto/Gashto.com/gashto/db.sqlite3")):
        with source_db(root / relative) as db:
            totals[source] = 0
            tables = {t[0] for t in db.execute("SELECT name FROM sqlite_master WHERE type='table'")
                      if re.fullmatch(r"(?:\w+_)?(?:venue|place|location)s?", t[0], re.IGNORECASE)}
            expected = {"core_place"} if source == "Gashto" else set()
            if tables != expected or (tables and db.execute("SELECT 1 FROM core_place LIMIT 1").fetchone()):
                raise CommandError(f"{source} changed. Review its schema and contents before importing.")

    directory = root / "Gashto/Goyral Map Extractor"
    exports = sorted(path for path in directory.glob("*.xlsx") if not path.name.startswith("~$"))
    if not exports:
        raise CommandError("No map exports were found.")
    for path in exports:
        for row_id, data in maps(path):
            yield f"Map/{path.stem}", row_id, data
