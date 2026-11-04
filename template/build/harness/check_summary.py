import json
import sys

d = json.load(sys.stdin)
for s in ["lint", "runtime", "layout", "motion", "contrast"]:
    x = d[s]
    print(f"   {s:8s} errors {x['errorCount']}  warnings {x['warningCount']}")
    for f in x["findings"]:
        if f.get("severity") in ("error", "warning") and f.get("code") != "composition_file_too_large":
            txt = (f.get("text") or f.get("message") or "")[:60]
            print(f"       {f['severity']} {f['code']} | {txt} | t = {f.get('time')}")
sys.exit(0 if d["ok"] else 1)
