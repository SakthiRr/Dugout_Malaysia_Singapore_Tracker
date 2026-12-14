import json
import unittest
from pathlib import Path

from collectors.malaysia.gsc.catalog import extract_public_catalog
from collectors.malaysia.gsc.schedule import parse_public_showtimes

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

    def test_gsc_public_catalog_parses_and_deduplicates_navigation(self):
        links = [
            "https://epaymentwebapp.gsc.com.my/showtime-by-movies/6288/godzilla-minus-zero?id=6288",
            "https://epaymentwebapp.gsc.com.my/showtime-by-movies?id=6288",
            "https://epaymentwebapp.gsc.com.my/cinemas/showtime-by-cinemas?location=216",
            "https://epaymentwebapp.gsc.com.my/cinemas/showtime-by-cinemas?location=216&hallGroup=VELVET163",
            "https://example.com/showtime-by-movies/999/untrusted?id=999",
        ]
        directory = "https://www.gsc.com.my/cinemas/gsc"
        records = [{"href": links[2], "source_url": directory, "text": "Showtimes", "next_heading": "Velvet Cinemas"}]
        catalog = extract_public_catalog(links, records)
        self.assertEqual([x["movie_id"] for x in catalog["movies"]], ["6288"])
        self.assertEqual(catalog["movies"][0]["slug"], "godzilla-minus-zero")
        self.assertEqual([x["location_id"] for x in catalog["cinemas"]], ["216"])
        self.assertEqual(catalog["movies"][0]["discovery_status"], "PUBLIC_BOOKING_LINK")
        self.assertIn("no showtime", catalog["scope"])

    def test_gsc_catalog_captures_visible_venue_labels(self):
        url = "https://epaymentwebapp.gsc.com.my/cinemas/showtime-by-cinemas?location=118"
        catalog = extract_public_catalog([url], [{"href": url, "source_url": "https://www.gsc.com.my/cinemas/gsc", "text": "Showtimes", "next_heading": "GSC Mid Valley"}])
        self.assertEqual(catalog["cinemas"][0]["venue_name"], "GSC Mid Valley")
        self.assertIn("official GSC cinema directory pages", catalog["scope"])

    def test_gsc_public_showtime_xml_parser_allowlists_session_fields(self):
        xml = """<locations parent_code="6288" parent_title="Godzilla Minus Zero">
          <location id="118" name="GSC Mid Valley" region="Kuala Lumpur" hallgroup="GSC">
            <child code="6288" title="Godzilla Minus Zero" duration="135" lang="JPN">
              <show id="SESSION-1" date="2026-12-14" display_date="14 Dec 2026" time="11:20" timestr="11:20AM" hid="HALL-2" hname="Hall 2" type="2D" type_desc="2D" hallfull="0" freelist="SECRET-IGNORED"/>
            </child>
          </location>
        </locations>"""
        records = parse_public_showtimes(xml)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["screening_date"], "2026-12-14")
        self.assertEqual(record["session_id"], "SESSION-1")
        self.assertEqual(record["venue"]["name"], "GSC Mid Valley")
        self.assertEqual(record["hall_name"], "Hall 2")
        self.assertEqual(record["time"], "11:20AM")
        self.assertNotIn("freelist", json.dumps(record))
        self.assertEqual(record["data_status"], "PUBLIC_SESSION_LISTING")


if __name__ == "__main__":
    unittest.main()
