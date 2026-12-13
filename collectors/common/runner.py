"""Project validation and SQLite initialization; no live collection is enabled yet."""
import argparse
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "operators.json"
SCHEMA = ROOT / "database" / "schema.sql"
DB = ROOT / "database" / "dugout_tracker.sqlite3"


def validate_config():
    data = json.loads(CONFIG.read_text(encoding="utf-8"))
    seen = set()
    for country, settings in data["countries"].items():
        if country not in {"MY", "SG"}:
            raise ValueError(f"Unsupported country code: {country}")
        if not settings.get("currency"):
            raise ValueError(f"Missing currency for {country}")
        for operator in settings["operators"]:
            key = (country, operator["id"])
            if key in seen:
                raise ValueError(f"Duplicate operator: {key}")
            seen.add(key)
            if operator["status"] not in {"research_pending", "backlog", "adapter_ready", "enabled"}:
                raise ValueError(f"Invalid operator status: {operator}")
    print(f"Configuration valid: {len(seen)} operators across {len(data['countries'])} countries.")


def init_db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB) as connection:
        connection.executescript(SCHEMA.read_text(encoding="utf-8"))
    print(f"SQLite database initialized: {DB}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--init-db", action="store_true")
    args = parser.parse_args()
    if args.validate:
        validate_config()
    if args.init_db:
        init_db()
    if not args.validate and not args.init_db:
        parser.print_help()
