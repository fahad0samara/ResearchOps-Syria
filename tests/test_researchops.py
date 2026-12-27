import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from researchops import Pipeline, parse_number, Cleaner, SchemaAuditor, MirrorChecker

BASE = dict(period="2026-07", publisher="WFP", source_url="https://example.org/x",
            definition="food basket", confidence="documented", publication_date="2026-08-01", label="x", unit="new_lira")

def test_arabic_numerals_and_multipliers():
    assert parse_number("١٠ آلاف") == 10000
    assert parse_number("10.85 مليون") == 10850000
    assert parse_number("1,682,500") == 1682500
    assert parse_number("لا رقم") is None

def test_old_lira_conversion():
    c = Cleaner().run([dict(BASE, value="1,682,500", unit="old_lira")])[0]
    assert c.value == 16825 and "converted" in c.unit

def test_missing_source_rejected():
    c = SchemaAuditor().run(Cleaner().run([dict(BASE, value=5, source_url="")]))[0]
    assert not c.usable and "missing:source_url" in c.issues

def test_growth_claim_flagged():
    c = SchemaAuditor().run(Cleaner().run([dict(BASE, value=55, definition="growth نمو", claim_type="growth")]))[0]
    assert not c.usable

def test_mirror_gap_and_period_refusal():
    a, b = SchemaAuditor().run(Cleaner().run([
        dict(BASE, value=10000, period="2026-m"), dict(BASE, value=39000, period="2026-m")]))
    m = MirrorChecker().check(a, b)
    assert m["verdict"] == "gap" and m["ratio"] == 3.9
    b2 = SchemaAuditor().run(Cleaner().run([dict(BASE, value=39000, period="2025-m")]))[0]
    assert MirrorChecker().check(a, b2)["verdict"] == "cannot_compare"

def test_pipeline_brief_refuses_unsupported():
    r = Pipeline().run([dict(BASE, value=16825), dict(BASE, value=55, publisher="", source_url="")])
    assert "⛔" in r["brief"] and r["trace"][-1]["agent"] == "brief_writer"
