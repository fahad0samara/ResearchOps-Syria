"""Reproducible time/cost benchmark. Cost is $0: stdlib only, no paid API."""
import json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from researchops import Pipeline
rows = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "published_rows.json"), encoding="utf-8"))
start = time.perf_counter(); result = Pipeline().run(rows); elapsed = time.perf_counter() - start
print(json.dumps({"rows": len(rows), "usable": sum(c["usable"] for c in result["claims"]),
 "rejected": sum(not c["usable"] for c in result["claims"]),
 "elapsed_seconds": round(elapsed, 6), "rows_per_second": round(len(rows)/elapsed,1) if elapsed else None,
 "api_cost_usd": 0.0, "note": "Local stdlib run; human review time is measured separately in HITL queue."}, ensure_ascii=False, indent=1))
