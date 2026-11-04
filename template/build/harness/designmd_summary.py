import json
import sys

d = json.load(sys.stdin)
for f in d["findings"]:
    if f["severity"] != "info":
        print("  ", f["severity"], f.get("path", ""), f["message"])
print("   errors:", d["summary"]["errors"], "warnings:", d["summary"]["warnings"])
sys.exit(1 if d["summary"]["errors"] else 0)
