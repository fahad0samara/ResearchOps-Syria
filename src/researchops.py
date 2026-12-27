"""ResearchOps Syria — multi-agent economic-research automation.

Deterministic four-stage pipeline: Cleaner -> SchemaAuditor -> MirrorChecker -> BriefWriter.
No LLM agent is claimed; MCP exposes the stages as tools for external agents.
Every number must carry period, publisher, source link, definition and
confidence before the BriefWriter may use it. Unsupported claims are refused,
never smoothed over.
"""
from __future__ import annotations
import re, unicodedata
from dataclasses import dataclass, field, asdict

AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
REQUIRED = ["value", "period", "publisher", "source_url", "definition", "confidence", "publication_date"]

@dataclass
class Claim:
    value: float | None
    period: str = ""
    publisher: str = ""
    source_url: str = ""
    definition: str = ""
    confidence: str = ""
    unit: str = ""
    label: str = ""
    publication_date: str = ""
    review_status: str = "pending_human_review"
    claim_type: str = "level"
    qualifier: str = ""
    derivation: str = ""
    issues: list = field(default_factory=list)

    @property
    def usable(self): return not self.issues and self.value is not None

def parse_number(raw) -> float | None:
    """Arabic/Western numerals, thousands separators, ٪, مليون/ألف multipliers."""
    if raw is None: return None
    if isinstance(raw, (int, float)): return float(raw)
    s = unicodedata.normalize("NFKC", str(raw)).translate(AR_DIGITS)
    if any(w in s for w in ("أكثر من", "اكثر من", "نحو", "حوالي", "تقريب")):
        return None  # qualified bounds are not exact values; caller must model qualifier
    mult = 1.0
    if "مليار" in s: mult = 1_000_000_000
    elif "مليون" in s: mult = 1_000_000
    elif any(w in s for w in ("ألف", "الف", "آلاف", "الاف")): mult = 1_000
    s = s.replace("٬", "").replace("٫", ".").replace("٪", "").replace("%", "")
    # comma is thousands separator only in strict 1,234 groups; decimal comma is ambiguous
    if "," in s and not re.fullmatch(r"[^\d]*-?\d{1,3}(,\d{3})+(\.\d+)?[^\d]*", s):
        return None
    s = s.replace(",", "")
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    return float(m.group()) * mult if m else None

def normalize_lira(value: float, unit: str) -> tuple[float, str]:
    """100 old lira = 1 new lira. Unknown unit is flagged, never guessed."""
    u = unit.strip().lower()
    if u in ("old_lira", "ليرة قديمة", "syp_old"): return value / 100.0, "new_lira (converted /100)"
    if u in ("new_lira", "ليرة جديدة", "syp_new"): return value, "new_lira"
    return value, "ambiguous_unit" if u in ("syp", "ليرة", "lira") else unit

class Cleaner:
    name = "cleaner"
    def run(self, rows: list[dict]) -> list[Claim]:
        out = []
        for r in rows:
            v = parse_number(r.get("value"))
            unit = str(r.get("unit", ""))
            if v is not None and "lira" in unit or "ليرة" in unit:
                v, unit = normalize_lira(v, unit) if v is not None else (None, unit)
            out.append(Claim(value=v, period=str(r.get("period", "")).strip(),
                publisher=str(r.get("publisher", "")).strip(),
                source_url=str(r.get("source_url", "")).strip(),
                definition=str(r.get("definition", "")).strip(),
                confidence=str(r.get("confidence", "")).strip(),
                unit=unit, label=str(r.get("label", "")).strip(),
                publication_date=str(r.get("publication_date", "")).strip(),
                review_status=str(r.get("review_status", "pending_human_review")).strip(),
                claim_type=str(r.get("claim_type", "level")).strip(),
                qualifier=str(r.get("qualifier", "")).strip(),
                derivation=str(r.get("derivation", "")).strip()))
        return out

class SchemaAuditor:
    name = "schema_auditor"
    def run(self, claims: list[Claim]) -> list[Claim]:
        for c in claims:
            d = asdict(c)
            for f in REQUIRED:
                if d[f] in (None, ""): c.issues.append(f"missing:{f}")
            if c.source_url and not c.source_url.startswith(("http://", "https://")):
                c.issues.append("source_url:not_http")
            if c.confidence and c.confidence not in ("documented", "derived", "unaudited", "low"):
                c.issues.append("confidence:unknown_label")
            if c.confidence in ("unaudited", "low"):
                c.issues.append("confidence:not_publishable")
            if c.unit == "ambiguous_unit":
                c.issues.append("unit:ambiguous")
            if c.claim_type == "growth" and not c.derivation:
                c.issues.append("growth_claim:needs_matched_periods_proof")
            if c.qualifier:
                c.issues.append("value:qualified_not_exact")
        return claims

class MirrorChecker:
    """Compare two counts of the same flow from two sides (e.g. Nasib/Jaber)."""
    name = "mirror_checker"
    def check(self, a: Claim, b: Claim) -> dict:
        if not (a.usable and b.usable):
            return {"verdict": "cannot_compare", "reason": "one side failed audit",
                    "a_issues": a.issues, "b_issues": b.issues}
        if a.period != b.period:
            return {"verdict": "cannot_compare", "reason": f"periods differ: {a.period} vs {b.period}"}
        if a.unit != b.unit or a.definition != b.definition:
            return {"verdict": "cannot_compare", "reason": "unit or definition differs"}
        if a.value <= 0 or b.value <= 0:
            return {"verdict": "cannot_compare", "reason": "non-positive count"}
        ratio = max(a.value, b.value) / max(min(a.value, b.value), 1e-9)
        return {"verdict": "gap" if ratio >= 1.5 else "consistent", "ratio": round(ratio, 2),
                "period": a.period,
                "note": "A gap is a research question (definitions, direction, coverage), "
                        "not proof of error or smuggling."}

class BriefWriter:
    name = "brief_writer"
    def write(self, claims: list[Claim], mirror: dict | None = None) -> str:
        lines = ["# موجز بحثي — كل رقم بفترته ومصدره", ""]
        for c in claims:
            if c.usable:
                lines.append(f"- {c.label}: {c.value:,.0f} {c.unit} | الفترة: {c.period} | "
                             f"الناشر: {c.publisher} | يقيس: {c.definition} | "
                             f"الثقة: {c.confidence} | تاريخ النشر: {c.publication_date} | "
                             f"مراجعة بشرية: {c.review_status} | المصدر: {c.source_url}")
            else:
                lines.append(f"- ⛔ {c.label or 'رقم'}: مرفوض من الموجز — {', '.join(c.issues)}")
        if mirror:
            lines += ["", f"فحص المرآة: {mirror['verdict']} {mirror.get('ratio', '')} — {mirror.get('note', mirror.get('reason', ''))}"]
        return "\n".join(lines)

class Pipeline:
    """Orchestrator agent: runs the chain, keeps a trace of every step."""
    def __init__(self):
        self.cleaner, self.auditor = Cleaner(), SchemaAuditor()
        self.mirror, self.writer = MirrorChecker(), BriefWriter()
        self.trace = []
    def run(self, rows: list[dict], mirror_pair: tuple[int, int] | None = None) -> dict:
        claims = self.cleaner.run(rows); self.trace.append({"agent": "cleaner", "rows": len(claims)})
        claims = self.auditor.run(claims)
        self.trace.append({"agent": "schema_auditor", "usable": sum(c.usable for c in claims),
                           "rejected": sum(not c.usable for c in claims)})
        mirror = None
        if mirror_pair:
            mirror = self.mirror.check(claims[mirror_pair[0]], claims[mirror_pair[1]])
            self.trace.append({"agent": "mirror_checker", "verdict": mirror["verdict"]})
        brief = self.writer.write(claims, mirror)
        self.trace.append({"agent": "brief_writer", "chars": len(brief)})
        return {"claims": [asdict(c) | {"usable": c.usable} for c in claims],
                "mirror": mirror, "brief": brief, "trace": self.trace}


def hitl_queue(claims: list[Claim]) -> list[dict]:
    """Human-in-the-loop queue: nothing is publishable until a person approves it."""
    return [{"label": c.label, "value": c.value, "period": c.period,
             "publication_date": c.publication_date, "source_url": c.source_url,
             "issues": c.issues, "review_status": c.review_status,
             "action": "approve_or_reject_with_reason"} for c in claims]

SourceAuditor = SchemaAuditor  # backwards-compatible alias; it audits schema, not source truth
