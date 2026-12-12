"""Make a camera file for the WebGL player without requiring Blender."""
import csv
import json
import math
import os
from pathlib import Path

base = Path(os.environ.get("TWT_BUILD_DIR", Path(__file__).resolve().parent/"build"))
base = base.expanduser().resolve()
path = base / "web" / "route.json"
with (base / "notes" / "flight.csv").open(encoding="utf-8", newline="") as f:
    r = csv.reader(f)
    if next(r) != ['frame','x','y','z','bearing','pitch','bank','lens']:
        raise ValueError("Unexpected flight.csv layout")
    rows = [[round(float(v), 4) for v in row[1:]] for row in r]
if len(rows) != 720 or any(len(row) != 7 for row in rows):
    raise ValueError("Expected exactly 720 camera samples")
path.parent.mkdir(exist_ok=True, parents=True)
path.write_text(json.dumps(rows, separators=(',',':')), encoding="utf-8")
travel = [math.dist(a[:3], b[:3]) for a,b in zip(rows,rows[1:])]
print("path",round(sum(travel),2),"m  peak",round(max(travel)*24,2),"m/s")
