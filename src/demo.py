import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from researchops import Pipeline
rows = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "published_rows.json")))
result = Pipeline().run(rows, mirror_pair=(0, 1))
print(result["brief"])
print("\nTRACE:", json.dumps(result["trace"], ensure_ascii=False))
from researchops import hitl_queue, Cleaner, SchemaAuditor
print("\nHITL QUEUE:", json.dumps(hitl_queue(SchemaAuditor().run(Cleaner().run(rows))), ensure_ascii=False))
