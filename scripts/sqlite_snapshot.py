"""Create, restore or compare Gashto SQLite snapshots without overwriting an existing file."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
CURRENT = ROOT / "backend/core/db.sqlite3"
TABLES = {
    "auth_user": "SELECT id,username,password,email,is_active,is_staff,is_superuser,date_joined FROM auth_user",
    "accounts_profile": "SELECT id,user_id,bio,phone_number,birth_date,avatar,city FROM accounts_profile",
    "events_event": "SELECT id,location_id,title,date,time,budget,creator_id FROM events_event",
    "events_event_participants": "SELECT id,event_id,user_id FROM events_event_participants",
    "ratings_rating": "SELECT id,event_id,user_id,score,comment FROM ratings_rating",
    "search_location": "SELECT id,name,description,city,address,open_time,close_time,price_range_min,"
                       "price_range_max,latitude,longitude,category_id FROM search_location",
    "search_category": "SELECT id,name FROM search_category",
}


def project_file(path):
    resolved = path.resolve()
    if not resolved.is_relative_to(ROOT):
        raise SystemExit("Use a path inside Gashto-DRF.")
    return resolved


def read(path):
    return sqlite3.connect(project_file(path).as_uri() + "?mode=ro", uri=True)


def check(db):
    if (db.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or
            db.execute("PRAGMA foreign_key_check").fetchone()):
        raise SystemExit("Database integrity check failed.")


def snapshot(source, target):
    target = project_file(target)
    if target.suffix != ".sqlite3" or target == CURRENT.resolve():
        raise SystemExit("Choose a new, private .sqlite3 destination.")
    with closing(read(source)) as db:
        check(db)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.touch(exist_ok=False)
        with closing(sqlite3.connect(target)) as copy:
            db.backup(copy)
            check(copy)
    print("Verified snapshot:", target)


def compare(original, migrated):
    with closing(read(original)) as before, closing(read(migrated)) as after:
        for db in (before, after):
            db.execute("BEGIN")
            check(db)
        for table, sql in TABLES.items():
            old = set(before.execute(sql))
            if not old.issubset(set(after.execute(sql))):
                raise SystemExit(f"Legacy record changed in {table}.")
            print(f"{table}: {len(old)} original rows preserved")
        print("Integrity and foreign key checks passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("backup", "restore", "compare"))
    parser.add_argument("file", type=Path)
    parser.add_argument("destination", type=Path, nargs="?")
    args = parser.parse_args()
    if args.action == "backup":
        snapshot(CURRENT, args.file)
    elif args.action == "restore":
        if not args.destination:
            parser.error("Restore requires a new .sqlite3 destination.")
        snapshot(args.file, args.destination)
        compare(args.file, args.destination)
    else:
        compare(args.file, args.destination or CURRENT)
