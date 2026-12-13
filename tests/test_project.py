import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ProjectConfigTests(unittest.TestCase):
    def test_country_currency_and_operators(self):
        data = json.loads((ROOT / "config/operators.json").read_text(encoding="utf-8"))
        self.assertEqual(data["countries"]["MY"]["currency"], "MYR")
        self.assertEqual(data["countries"]["SG"]["currency"], "SGD")
        self.assertIn("gsc", [x["id"] for x in data["countries"]["MY"]["operators"]])
        self.assertIn("tgv", [x["id"] for x in data["countries"]["MY"]["operators"]])
        self.assertIn("fst", [x["id"] for x in data["countries"]["MY"]["operators"]])

    def test_schema_has_historical_snapshot_tables(self):
        schema = (ROOT / "database/schema.sql").read_text(encoding="utf-8")
        self.assertIn("CREATE TABLE IF NOT EXISTS screening_snapshots", schema)
        self.assertIn("CREATE TABLE IF NOT EXISTS ticket_prices", schema)


if __name__ == "__main__":
    unittest.main()
