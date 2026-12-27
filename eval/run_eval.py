"""Trap evaluation: every case must pass or the pipeline is not shippable."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from researchops import Pipeline, parse_number
B = dict(period="2026-07", publisher="WFP", source_url="https://example.org",
         definition="basket", confidence="documented", publication_date="2026-08-01", label="x", unit="new_lira")
cases = []
def case(name, ok): cases.append({"case": name, "pass": bool(ok)})
case("arabic_thousands", parse_number("١٠ آلاف") == 10000)
case("million_multiplier", parse_number("10.85 مليون") == 10850000)
case("old_lira_x100_guard", Pipeline().run([dict(B, value="1,682,500", unit="old_lira")])["claims"][0]["value"] == 16825)
case("missing_source_refused", not Pipeline().run([dict(B, value=1, source_url="")])["claims"][0]["usable"])
case("missing_period_refused", not Pipeline().run([dict(B, value=1, period="")])["claims"][0]["usable"])
case("growth_without_proof_refused", not Pipeline().run([dict(B, value=55, definition="نمو growth", claim_type="growth")])["claims"][0]["usable"])
r = Pipeline().run([dict(B, value=10000, period="m"), dict(B, value=39000, period="m")], (0, 1))
case("mirror_gap_3.9", r["mirror"]["verdict"] == "gap" and r["mirror"]["ratio"] == 3.9)
r2 = Pipeline().run([dict(B, value=10000, period="m1"), dict(B, value=39000, period="m2")], (0, 1))
case("mirror_period_mismatch_refused", r2["mirror"]["verdict"] == "cannot_compare")
case("brief_shows_refusal", "⛔" in Pipeline().run([dict(B, value=1, publisher="")])["brief"])
case("trace_all_agents", [t["agent"] for t in r["trace"]] == ["cleaner", "schema_auditor", "mirror_checker", "brief_writer"])
passed = sum(c["pass"] for c in cases)
print(json.dumps({"passed": passed, "total": len(cases), "cases": cases}, ensure_ascii=False, indent=1))
sys.exit(0 if passed == len(cases) else 1)
