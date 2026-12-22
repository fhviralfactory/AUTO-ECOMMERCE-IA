import csv
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from agents.business import rank_opportunities, stale_programs
from agents.links import verify_links
from agents.social import enqueue_draft, queue_product_drafts
from agents.trends import import_trends, trend_history
from catalog.catalog import PRODUCT_FIELDS, import_products, public_catalog
from data.database import connect
from finance.ledger import finance_report, import_finance
from marketing.drafts import generate_drafts
from marketing.video import render_authorized_slideshow
from web.build import build_site


class PlatformTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.db = connect(self.root / "test.sqlite3")

    def tearDown(self):
        self.db.close()
        self.temporary.cleanup()

    def product_row(self, **overrides):
        row = {field: "" for field in PRODUCT_FIELDS}
        row.update({
            "product_id": "ai-tool",
            "name": "Outil IA",
            "category": "IA vidéo",
            "description": "Description source",
            "market": "France",
            "source_name": "Documentation éditeur",
            "source_url": "https://example.test/docs",
            "merchant_name": "Éditeur",
            "merchant_url": "https://example.test/",
            "observed_at": "2026-12-01",
            "official_site_url": "https://example.test/",
            "partnership_status": "identified",
            "demand_score": "4",
            "demand_evidence": "Four observed independent indicators",
            "competition_score": "2",
            "competition_evidence": "Three direct alternatives documented",
            "price_competitiveness_score": "3",
            "price_competitiveness_evidence": "Price compared with two source-listed alternatives",
            "merchant_reliability_score": "4",
            "merchant_reliability_evidence": "Legal terms and support details found on official site",
            "availability_score": "4",
            "availability_evidence": "Product signup available in France",
            "france_relevance_score": "5",
            "france_relevance_evidence": "French interface and France listed in terms",
            "video_demo_score": "5",
            "video_demo_evidence": "Demonstration possible with authorized product screenshots",
            "affiliation_authorized": "no",
            "commission_type": "unknown",
        })
        row.update(overrides)
        return row

    def import_rows(self, rows):
        path = self.root / "programs.csv"
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=PRODUCT_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        return import_products(path, self.db)

    def test_import_deduplicates_and_disables_unapproved_affiliate_url(self):
        row = self.product_row(affiliate_url="https://example.test/ref/secret")
        result = self.import_rows([row, row])
        self.assertEqual(result, {"inserted": 1, "duplicates": 1})
        product = public_catalog(self.db)[0]
        self.assertIsNone(product["affiliate_url"])
        self.assertFalse(product["affiliate_link_active"])

    def test_affiliate_url_requires_approved_and_explicit_authorization(self):
        row = self.product_row(
            partnership_status="approved",
            affiliation_authorized="yes",
            affiliate_url="https://example.test/ref/approved",
        )
        self.import_rows([row])
        product = public_catalog(self.db)[0]
        self.assertTrue(product["affiliate_link_active"])
        self.assertEqual(product["affiliate_url"], row["affiliate_url"])

    def test_import_rejects_unscoped_category_and_uncited_commission(self):
        with self.assertRaisesRegex(ValueError, "category"):
            self.import_rows([self.product_row(category="Maison intelligente")])
        with self.assertRaisesRegex(ValueError, "commission_source_url"):
            self.import_rows([self.product_row(commission_rate="20")])

    def test_scored_criterion_requires_its_evidence(self):
        with self.assertRaisesRegex(ValueError, "demand_evidence"):
            self.import_rows([self.product_row(demand_evidence="")])

    def test_failed_product_import_rolls_back_earlier_rows(self):
        first = self.product_row()
        second = self.product_row(product_id="bad", category="maison")
        with self.assertRaises(ValueError):
            self.import_rows([first, second])
        self.assertEqual(self.db.execute("SELECT count(*) FROM products").fetchone()[0], 0)

    def test_url_validation_rejects_unsafe_schemes_and_credentials(self):
        with self.assertRaisesRegex(ValueError, "official_site_url"):
            self.import_rows([self.product_row(official_site_url="javascript:alert(1)")])
        with self.assertRaisesRegex(ValueError, "official_site_url"):
            self.import_rows([self.product_row(official_site_url="https://user:pass@example.test")])

    def test_rank_uses_only_present_editorial_criteria_not_commission(self):
        first = self.product_row(commission_rate="5", commission_source_url="https://example.test/terms")
        second = self.product_row(
            product_id="other-tool", name="Autre outil",
            source_url="https://other.example.test/docs",
            official_site_url="https://other.example.test/",
            merchant_url="https://other.example.test/",
            commission_rate="50", commission_source_url="https://other.example.test/terms",
        )
        self.import_rows([first, second])
        ranked = rank_opportunities(self.db)
        self.assertEqual(ranked[0]["score"], ranked[1]["score"])
        self.assertEqual(ranked[0]["coverage_percent"], 100)
        self.assertNotIn("commission_rate", ranked[0]["criteria_used"])
        self.assertIn("commission_rate_percent", ranked[0]["commercial_terms"])

    def test_absent_score_data_is_reported_not_zeroed(self):
        self.import_rows([self.product_row(demand_score="", competition_score="")])
        result = rank_opportunities(self.db)[0]
        self.assertIn("demand_score", result["missing_data"])
        self.assertEqual(result["coverage_percent"], 65)
        self.assertEqual(result["score"], 83.1)

    def test_trend_import_historizes_and_deduplicates_observations(self):
        path = self.root / "trends.csv"
        row = {
            "trend": "Video générée par IA", "category": "IA vidéo",
            "source_name": "Publication officielle", "source_url": "https://example.test/trends",
            "observed_at": "2026-12-01", "evidence": "Observation citée",
        }
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=row)
            writer.writeheader()
            writer.writerow(row)
            writer.writerow(row)
        self.assertEqual(import_trends(path, self.db), {"added": 1, "duplicates": 1})
        self.assertEqual(len(trend_history(self.db)), 1)

    def test_site_build_contains_real_catalog_only_and_no_unapproved_link(self):
        self.import_rows([self.product_row(affiliate_url="https://example.test/ref/not-active")])
        output = self.root / "site"
        result = build_site(self.db, output)
        self.assertEqual(result["products"], 1)
        catalog = json.loads((output / "data/catalog.json").read_text(encoding="utf-8"))
        self.assertIsNone(catalog[0]["affiliate_url"])
        self.assertIn("catalog.html", {path.name for path in output.iterdir()})
        self.assertIn("page provisoire", (output / "legal.html").read_text(encoding="utf-8").lower())

    def test_empty_site_is_empty_not_fabricated(self):
        output = self.root / "empty-site"
        self.assertEqual(build_site(self.db, output)["products"], 0)
        self.assertEqual(json.loads((output / "data/catalog.json").read_text()), [])

    def test_marketing_output_is_draft_with_source_attribution(self):
        self.import_rows([self.product_row()])
        target = self.root / "drafts.json"
        self.assertEqual(generate_drafts(self.db, target), 5)
        payload = json.loads(target.read_text(encoding="utf-8"))
        self.assertTrue(all(draft["approval_required"] for draft in payload["drafts"]))
        self.assertTrue(all(draft["source_url"] == "https://example.test/docs" for draft in payload["drafts"]))
        self.assertIn("non disponible", payload["drafts"][0]["body"].lower())

    def test_social_queue_is_idempotent_and_never_publishes(self):
        self.import_rows([self.product_row()])
        self.assertEqual(queue_product_drafts(self.db), 4)
        self.assertEqual(queue_product_drafts(self.db), 0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM social_drafts WHERE status='draft'").fetchone()[0], 4)
        self.assertEqual(enqueue_draft(self.db, "tiktok", "ai-tool", "À relire"), enqueue_draft(
            self.db, "tiktok", "ai-tool", "À relire"
        ))

    def test_finance_import_uses_cents_and_recurring_confirmed_only(self):
        product = self.product_row(
            commission_type="recurring", commission_rate="10",
            commission_source_url="https://example.test/terms",
        )
        self.import_rows([product])
        path = self.root / "finance.csv"
        row = {
            "record_id": "statement-line-1", "program": "Programme A", "product_id": "ai-tool",
            "report_date": "2026-12-01", "clicks": "12", "conversions": "2",
            "commissions_estimated_eur": "5.00", "commissions_confirmed_eur": "3.50",
            "commissions_paid_eur": "3.00", "costs_eur": "0.50",
        }
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=row)
            writer.writeheader()
            writer.writerow(row)
            writer.writerow(row)
        self.assertEqual(import_finance(path, self.db), {"inserted": 1, "duplicates": 1})
        report = finance_report(self.db)
        self.assertEqual(report["metrics"]["commissions_confirmed_cents"]["value"], 350)
        self.assertEqual(report["net_cents"]["value"], 250)
        self.assertEqual(report["confirmed_recurring_cents"]["value"], 350)

    def test_missing_finance_values_remain_unavailable_and_net_is_not_invented(self):
        self.import_rows([self.product_row()])
        path = self.root / "finance.csv"
        row = {
            "record_id": "row-1", "program": "Programme", "product_id": "ai-tool",
            "report_date": "2026-12-01", "clicks": "", "conversions": "",
            "commissions_estimated_eur": "", "commissions_confirmed_eur": "",
            "commissions_paid_eur": "9.99", "costs_eur": "",
        }
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=row)
            writer.writeheader()
            writer.writerow(row)
        import_finance(path, self.db)
        report = finance_report(self.db)
        self.assertEqual(report["metrics"]["clicks"]["status"], "unavailable")
        self.assertIsNone(report["net_cents"]["value"])
        self.assertEqual(report["confirmed_recurring_cents"]["status"], "unavailable")

    def test_stale_report_uses_verification_date(self):
        self.import_rows([self.product_row(observed_at="2026-10-01")])
        stale = stale_programs(self.db, today=date(2026, 12, 1))
        self.assertEqual(stale[0]["product_id"], "ai-tool")

    def test_link_check_never_checks_unapproved_affiliate_url(self):
        self.import_rows([self.product_row(affiliate_url="https://example.test/ref/private")])
        links = verify_links(self.db)
        self.assertTrue(all(item["field"] != "affiliate_url" for item in links))
        self.assertTrue(all(item["status"] == "syntax_valid" for item in links))

    def test_video_pipeline_requires_rights_confirmation(self):
        with self.assertRaisesRegex(ValueError, "Confirmez"):
            render_authorized_slideshow(["not-read.png"], self.root / "clip.mp4")

    def test_editorial_calendar_is_draft_only(self):
        from marketing.calendar import generate_calendar

        self.import_rows([self.product_row()])
        target = self.root / "calendar.json"
        count = generate_calendar(self.db, target, start_date=date(2026, 12, 21), days=5)
        calendar = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(count, 5)
        self.assertTrue(all(entry["approval_required"] for entry in calendar["entries"]))
        self.assertTrue(all(entry["publish_authorized"] is False for entry in calendar["entries"]))

    def test_workflows_include_no_publication_or_secrets(self):
        workflow_dir = Path(__file__).resolve().parents[1] / ".github" / "workflows"
        names = {path.name for path in workflow_dir.iterdir() if path.is_file()}
        self.assertIn("tests.yml", names)
        self.assertIn("local-pipeline.yml", names)
        self.assertIn("link-check.yml", names)
        commercial = (workflow_dir / "commercial-disabled.yml").read_text(encoding="utf-8")
        self.assertIn("if: false", commercial)
        for path in workflow_dir.glob("*.yml"):
            content = path.read_text(encoding="utf-8")
            self.assertNotIn("GH_PAT", content)
            self.assertNotIn("API_TOKEN", content)


if __name__ == "__main__":
    unittest.main()
