"""MCP server (stdio, JSON-RPC 2.0) exposing ResearchOps tools to any agent.

Tools: clean_dataset, audit_claims, mirror_check, make_brief.
Run: python3 src/mcp_server.py   (speaks newline-delimited JSON-RPC)
"""
import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from researchops import Pipeline, Cleaner, SchemaAuditor, MirrorChecker

TOOLS = [
 {"name": "clean_dataset", "description": "Clean Arabic/Western numerals, multipliers and lira units into claims.",
  "inputSchema": {"type": "object", "properties": {"rows": {"type": "array"}}, "required": ["rows"]}},
 {"name": "audit_claims", "description": "Audit claims for period/publisher/source/definition/confidence; reject unsupported.",
  "inputSchema": {"type": "object", "properties": {"rows": {"type": "array"}}, "required": ["rows"]}},
 {"name": "mirror_check", "description": "Compare two audited counts of the same flow; refuses mismatched periods.",
  "inputSchema": {"type": "object", "properties": {"a": {"type": "object"}, "b": {"type": "object"}}, "required": ["a", "b"]}},
 {"name": "make_brief", "description": "Full pipeline: clean -> audit -> mirror -> Arabic brief with refusals shown.",
  "inputSchema": {"type": "object", "properties": {"rows": {"type": "array"},
                  "mirror_pair": {"type": "array", "items": {"type": "integer"}}}, "required": ["rows"]}},
]

def call(name, args):
    p = Pipeline()
    if name == "clean_dataset":
        from dataclasses import asdict
        return [asdict(c) for c in Cleaner().run(args["rows"])]
    if name == "audit_claims":
        from dataclasses import asdict
        return [asdict(c) | {"usable": c.usable} for c in SchemaAuditor().run(Cleaner().run(args["rows"]))]
    if name == "mirror_check":
        a, b = SchemaAuditor().run(Cleaner().run([args["a"], args["b"]]))
        return MirrorChecker().check(a, b)
    if name == "make_brief":
        mp = tuple(args["mirror_pair"]) if args.get("mirror_pair") else None
        return p.run(args["rows"], mp)
    raise ValueError(f"unknown tool {name}")

def main():
    for line in sys.stdin:
        if not line.strip(): continue
        try:
            req = json.loads(line)
        except Exception:
            print(json.dumps({"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Parse error"}}), flush=True); continue
        if "id" not in req:
            continue  # notification: no response
        method, rid = req.get("method"), req.get("id")
        try:
            if method == "initialize":
                result = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}},
                          "serverInfo": {"name": "researchops-syria", "version": "0.1.0"}}
            elif method == "tools/list":
                result = {"tools": TOOLS}
            elif method == "tools/call":
                out = call(req["params"]["name"], req["params"].get("arguments", {}))
                result = {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}]}
            elif method == "ping":
                result = {}
            else:
                print(json.dumps({"jsonrpc":"2.0","id":rid,"error":{"code":-32601,"message":"Method not found"}}, ensure_ascii=False), flush=True); continue
            print(json.dumps({"jsonrpc": "2.0", "id": rid, "result": result}, ensure_ascii=False), flush=True)
        except Exception as e:
            print(json.dumps({"jsonrpc": "2.0", "id": rid,
                              "error": {"code": -32000, "message": str(e)}}, ensure_ascii=False), flush=True)

if __name__ == "__main__":
    main()
