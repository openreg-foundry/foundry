"""Comprehensive deterministic unit, schema, and guardrail tests for OpenReg Foundry."""

from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_module(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


fda_ext = _load_module("fda_extractor", "actors/fda-510k-predicate-graph/src/extractor.py")
eudamed_norm = _load_module("eudamed_normalizer", "actors/eu-eudamed-device-extractor/src/normalizer.py")
ct_norm = _load_module("ct_normalizer", "actors/clinicaltrials-device-intel/src/normalizer.py")
cms_norm = _load_module("cms_normalizer", "actors/cms-facility-deficiencies/src/normalizer.py")
permits_norm = _load_module("permits_normalizer", "actors/us-commercial-permits-unified/src/normalizer.py")
usaspending_norm = _load_module("usaspending_normalizer", "actors/usaspending-recompete-radar/src/normalizer.py")
psi_parser = _load_module("psi_parser", "actors/bulk-pagespeed-cwv-auditor/src/parser.py")
rag_conv = _load_module("rag_converter", "actors/rag-pdf-to-markdown-tables/src/converter.py")
tech_det = _load_module("tech_detector", "actors/b2b-tech-stack-signals/src/detector.py")
sm_parser = _load_module("sitemap_parsers", "actors/bulk-sitemap-rss-link-auditor/src/parsers.py")
canary_mod = _load_module("ops_canary", "ops/canary.py")
telemetry_mod = _load_module("ops_telemetry", "ops/portfolio_telemetry.py")


class TestFda510kExtractor(unittest.TestCase):
    def test_summary_pdf_url_conventions(self):
        self.assertEqual(
            fda_ext.build_summary_pdf_url("K231290"),
            "https://www.accessdata.fda.gov/cdrh_docs/pdf23/K231290.pdf",
        )
        self.assertEqual(
            fda_ext.build_summary_pdf_url("k081234"),
            "https://www.accessdata.fda.gov/cdrh_docs/pdf8/K081234.pdf",
        )
        self.assertEqual(
            fda_ext.build_summary_pdf_url("K001234"),
            "https://www.accessdata.fda.gov/cdrh_docs/pdf/K001234.pdf",
        )
        with self.assertRaises(ValueError):
            fda_ext.build_summary_pdf_url("INVALID")

    def test_extract_predicates_filters_self_and_ranks_confidence(self):
        pages = [
            "510(k) Summary for K231290. Substantial equivalence is claimed to primary predicate K210455 and reference device DEN190012.",
            "Additional testing referenced P180044 in literature. Also mentions K210455 again.",
        ]
        preds = fda_ext.extract_predicates_from_pages(pages, self_k_number="K231290")
        ids = [p["id"] for p in preds]
        self.assertNotIn("K231290", ids)
        self.assertEqual(ids[:2], ["DEN190012", "K210455"])
        self.assertEqual(preds[0]["confidence"], "high")
        self.assertEqual(preds[0]["type"], "de_novo")
        self.assertEqual(preds[2]["id"], "P180044")
        self.assertEqual(preds[2]["type"], "pma")

    def test_maude_summary_reports_counts_without_failure_rate(self):
        events = [
            {"event_type": "Malfunction", "device_problem_text": ["Software Problem"], "patient": [{"patient_problems": ["No Clinical Signs"]}]},
            {"event_type": "Injury", "device_problem_text": ["Software Problem", "Battery Problem"], "patient": []},
        ]
        summary = fda_ext.summarize_maude_events("qas", events)
        self.assertEqual(summary["product_code"], "QAS")
        self.assertEqual(summary["sampled_event_count"], 2)
        self.assertEqual(summary["top_device_problems"][0]["problem"], "Software Problem")
        self.assertEqual(summary["top_device_problems"][0]["count"], 2)
        self.assertNotIn("failure_rate", summary)
        self.assertIn("denominator", summary["passive_surveillance_note"].lower())


class TestEudamedAndClinicalTrials(unittest.TestCase):
    def test_eudamed_device_and_actor_normalization(self):
        dev = eudamed_norm.normalize_eudamed_device({
            "uuid": "abc-123",
            "primaryDi": "08712345678901",
            "basicUdi": "87123456BASIC",
            "tradeName": "CardioFlow Stent",
            "riskClass": "CLASS_III",
            "emdn": {"code": "P070402", "description": "Coronary stents"},
            "manufacturerSrn": "NL-MF-000012345",
        })
        self.assertEqual(dev["record_type"], "eudamed_device")
        self.assertEqual(dev["emdn_code"], "P070402")
        self.assertIn("abc-123", dev["source_url"])

        actor = eudamed_norm.normalize_eudamed_actor({
            "uuid": "eo-999",
            "eudamedIdentifier": "DE-MF-000098765",
            "name": "Example MedTech GmbH",
            "countryIso2Code": "DE",
        })
        self.assertEqual(actor["srn"], "DE-MF-000098765")
        self.assertEqual(actor["country_iso2"], "DE")

    def test_clinicaltrials_device_filter_and_flatten(self):
        device_study = {
            "hasResults": True,
            "protocolSection": {
                "identificationModule": {"nctId": "NCT06001234", "briefTitle": "AI Chest X-Ray Triage"},
                "statusModule": {"overallStatus": "RECRUITING", "primaryCompletionDateStruct": {"date": "2027-06"}},
                "sponsorCollaboratorsModule": {"leadSponsor": {"name": "Radiology AI Corp", "class": "INDUSTRY"}},
                "designModule": {"studyType": "INTERVENTIONAL", "enrollmentInfo": {"count": 450}},
                "armsInterventionsModule": {"interventions": [{"type": "DEVICE", "name": "RadTriage v2"}]},
                "oversightModule": {"isFdaRegulatedDevice": True},
                "conditionsModule": {"conditions": ["Pneumothorax"]},
            },
            "resultsSection": {"adverseEventsModule": {"seriousEvents": [{"term": "None"}]}},
        }
        drug_study = {
            "protocolSection": {
                "armsInterventionsModule": {"interventions": [{"type": "DRUG", "name": "Placebo"}]}
            }
        }
        self.assertTrue(ct_norm.has_device_intervention(device_study))
        self.assertFalse(ct_norm.has_device_intervention(drug_study))
        norm = ct_norm.normalize_device_trial(device_study)
        self.assertEqual(norm["nct_id"], "NCT06001234")
        self.assertEqual(norm["device_interventions"], ["RadTriage v2"])
        self.assertEqual(norm["serious_adverse_event_terms_count"], 1)


class TestCmsAndPermitsNormalizers(unittest.TestCase):
    def test_cms_deficiency_join_and_severity(self):
        rec = cms_norm.normalize_deficiency_record(
            {
                "cms_certification_number_ccn": "455123",
                "provider_name": "Sunrise Care Center",
                "state": "tx",
                "scope_severity_code": "k",
                "survey_date": "2026-09-15",
                "deficiency_tag_number": "0689",
            },
            {
                "cms_certification_number_ccn": "455123",
                "overall_rating": "2",
                "number_of_certified_beds": "120",
                "telephone_number": "5125550199",
            },
        )
        self.assertEqual(rec["state"], "TX")
        self.assertEqual(rec["severity_tier"], "immediate_jeopardy")
        self.assertTrue(rec["is_immediate_jeopardy"])
        self.assertEqual(rec["overall_rating"], "2")

    def test_unified_permits_all_five_cities(self):
        samples = {
            "nyc": {"job_filing_number": "M01", "issued_date": "2026-11-01T00:00:00", "estimated_job_costs": "950000", "house_no": "100", "street_name": "BROADWAY", "job_description": "Commercial office tenant buildout with new HVAC chiller"},
            "chicago": {"permit_": "10099", "issue_date": "2026-11-02", "reported_cost": "$620,000", "street_number": "200", "street_name": "WACKER", "work_description": "Commercial rooftop solar PV array and electrical switchgear"},
            "austin": {"permit_number": "2026-01", "issue_date": "2026-11-03", "total_job_valuation": "400000", "original_address1": "500 Congress Ave", "permit_class_mapped": "Commercial", "description": "Restaurant grease trap plumbing and fire sprinkler"},
            "seattle": {"permitnum": "6991", "issueddate": "2026-11-04", "estprojectcost": "1200000", "originaladdress1": "400 Pine St", "permitclassmapped": "Commercial", "description": "New construction retail shell"},
            "san_francisco": {"permit_number": "202611", "issued_date": "2026-11-05", "revised_cost": "350000", "street_number": "1", "street_name": "Market", "proposed_use": "office", "description": "Interior tenant improvement"},
        }
        for city, raw in samples.items():
            norm = permits_norm.normalize_permit(city, raw)
            self.assertEqual(norm["city_key"], city)
            self.assertTrue(norm["is_commercial"], f"Expected commercial=True for {city}")
            self.assertGreaterEqual(norm["estimated_valuation_usd"], 350000.0)

        self.assertIn("hvac", permits_norm.classify_trades("Replace rooftop unit RTU and ductwork"))
        self.assertFalse(permits_norm.is_commercial_permit("Single-family backyard deck", "Residential", "Single Family", 45000.0))

    def test_usaspending_recompete_window_and_normalization(self):
        from datetime import date
        ref = date(2026, 12, 20)
        rec = usaspending_norm.normalize_award_record(
            {
                "Award ID": "FA872124C0001",
                "Recipient Name": "ACME CYBER LLC",
                "Award Amount": 12500000.5,
                "Awarding Agency": "Department of Defense",
                "NAICS Code": "541512",
                "Start Date": "2024-01-01",
                "End Date": "2027-04-01",
                "Description": "Zero trust cybersecurity engineering support",
                "generated_internal_id": "CONT_AWD_FA872124C0001",
            },
            today=ref,
        )
        self.assertEqual(rec["recompete_window"], "imminent_0_6m")
        self.assertEqual(rec["days_until_expiration"], 102)
        self.assertIn("CONT_AWD_FA872124C0001", rec["usaspending_url"])


class TestContractsAndGuardrails(unittest.TestCase):
    def test_static_actor_contracts_pass(self):
        results = canary_mod.validate_static_contracts()
        self.assertEqual(len(results), 9)
        for r in results:
            self.assertEqual(r["status"], "pass", f"Contract failure: {r}")

    def test_new_high_demand_actors_deterministic_logic(self):
        # PageSpeed parser
        psi = psi_parser.normalize_psi_response("https://example.com", "mobile", {
            "lighthouseResult": {
                "categories": {"performance": {"score": 0.94}, "seo": {"score": 1.0}},
                "audits": {"largest-contentful-paint": {"numericValue": 1450.2}},
            }
        })
        self.assertEqual(psi["performance_score"], 94)
        self.assertEqual(psi["lcp_ms"], 1450.2)

        # RAG PDF markdown table & chunker
        md_tbl = rag_conv.table_to_markdown([["Col A", "Col B"], ["1", "2"]])
        self.assertIn("| Col A | Col B |", md_tbl)
        chunks = rag_conv.chunk_markdown("A" * 4500, chunk_size_chars=2000, overlap_chars=200)
        self.assertGreaterEqual(len(chunks), 3)

        # Tech stack detector
        det = tech_det.analyze_html_and_headers(
            "demo.com", 200, {"cf-ray": "123"},
            "<title>Demo</title><script src='https://cdn.shopify.com/x.js'></script><a href='/pricing'>Pricing</a>"
        )
        self.assertEqual(det["cms_or_platform"], "Shopify")
        self.assertTrue(det["has_pricing_link"])
        self.assertEqual(tech_det.detect_email_provider(["1 aspmx.l.google.com"]), "Google Workspace")

        # Sitemap & RSS parser
        children, entries = sm_parser.parse_sitemap_xml("<urlset><url><loc>https://example.com/a</loc></url></urlset>")
        self.assertEqual(children, [])
        self.assertEqual(entries[0]["url"], "https://example.com/a")
        rss_items = sm_parser.parse_rss_or_atom("<rss><channel><item><title>Post</title><link>https://example.com/p</link></item></channel></rss>", "https://example.com/feed")
        self.assertEqual(rss_items[0]["title"], "Post")

    def test_spend_guardrail_levels(self):
        self.assertEqual(telemetry_mod.check_spend_guardrail(12.5)["guardrail_status"], "OK")
        self.assertEqual(telemetry_mod.check_spend_guardrail(55.0)["guardrail_status"], "SOFT_ALERT")
        self.assertEqual(telemetry_mod.check_spend_guardrail(105.0)["guardrail_status"], "HARD_PAUSE")

    def test_templates_and_mcp_registry_json_valid(self):
        for folder in (ROOT / "templates" / "n8n", ROOT / "templates" / "clay"):
            files = list(folder.glob("*.json"))
            self.assertGreaterEqual(len(files), 3)
            for path in files:
                parsed = json.loads(path.read_text(encoding="utf-8"))
                self.assertIsInstance(parsed, dict)

        pkg = json.loads((ROOT / "mcp-server" / "package.json").read_text(encoding="utf-8"))
        srv = json.loads((ROOT / "mcp-server" / "server.json").read_text(encoding="utf-8"))
        self.assertEqual(pkg["mcpName"], srv["name"])
        self.assertEqual(pkg["version"], srv["version"])


if __name__ == "__main__":
    unittest.main()
