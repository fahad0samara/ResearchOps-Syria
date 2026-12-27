# ResearchOps Syria

**ببساطة:** أداة تساعد الباحث ينظف أرقاماً عربية ويتأكد أن كل رقم معه فترته وناشره ورابط مصدره وتاريخ نشره وتعريفه، قبل ما يدخل أي موجز. الرقم الناقص يُرفض علناً، والفترات المختلفة لا تُقارن، ولا شيء يُنشر قبل مراجعة بشرية.

By Fahad Samara. A deterministic four-stage pipeline — Cleaner → SchemaAuditor → MirrorChecker → BriefWriter — exposed as MCP tools for external agents. It does **not** claim autonomous LLM agents, and the schema auditor does not prove a source is true; human review (HITL) remains mandatory.

## Real published data
`data/published_rows.json` contains 11 published figures plus one labelled synthetic trap: Jaber/Nasib truck counts with different periods (the mirror check refuses direct comparison), WFP minimum expenditure basket May–July 2026 with food component and unskilled wage, Latakia/Tartus 2025 tonnage, and Damascus/Aleppo 2025 passengers and flights. Every row carries period, publisher, source URL, publication date, definition and confidence. Links were opened and checked on 2026-12-27.

## Run
```bash
python3 src/demo.py          # Arabic brief + trace + HITL queue
python3 eval/run_eval.py     # trap evaluation
python3 eval/benchmark.py    # reproducible time/cost benchmark ($0 API cost)
python3 src/mcp_server.py    # MCP stdio JSON-RPC server
python3 -m pytest -q         # tests, if pytest is installed
```

## MCP tools
`clean_dataset`, `audit_claims`, `mirror_check`, `make_brief`.

## Guardrails
- `unaudited`/`low` confidence never enters the brief or mirror check.
- Growth claims require an explicit derivation with matched periods.
- Mirror comparison requires identical period, unit and definition, and positive counts.
- Qualified values such as «أكثر من» are not treated as exact numbers.
- Ambiguous lira units are rejected; old→new lira conversion is labelled.
- Every claim starts as `pending_human_review` in the HITL queue.

## Limits
Schema completeness is not source truth. Published rows are a curated starter set, not a live scheduled feed. Source links can move; re-verify before research use. Licence: MIT for code; source data remains under its publishers' terms.
