"""Learn from our own results: log each posted video's scores, then compare with retention.

1. After a video is checked and posted, call log_scores(...) with its YouTube video id.
2. Export retention from YouTube Studio (Advanced mode > Content > columns
   "Video", "Average percentage viewed (%)", optional "Stayed to watch (%)") as CSV.
3. Run calibrate(...). With 20 or more matched videos it fits score -> retention
   and shows which sheet items actually go with higher retention for us.
"""

import csv
import json
import math
from pathlib import Path

MIN_N = 20


def log_scores(log_path, video_id, report, title="", channel=""):
    row = {"video_id": video_id, "title": title, "channel": channel, "total": report.total,
           "complete": report.complete,
           "items": {k: s for k, (s, _) in report.sheet.items() if s is not None}}
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")


def _pearson(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx == 0 or syy == 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(sxx * syy)


def _read_retention(csv_path):
    """Map video id -> average % viewed. Accepts YouTube Studio's column names."""
    out = {}
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            vid = (row.get("video_id") or row.get("Content") or row.get("Video") or "").strip()
            pct = (row.get("avg_percent_viewed") or row.get("Average percentage viewed (%)") or "").strip()
            if vid and pct:
                try:
                    out[vid] = float(pct.rstrip("%"))
                except ValueError:
                    continue
    return out


def calibrate(log_path, retention_csv, out_path=None):
    retention = _read_retention(retention_csv)
    rows = []
    for line in Path(log_path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            if row.get("complete") and row["video_id"] in retention:
                rows.append((row, retention[row["video_id"]]))
    result = {"n": len(rows), "min_n": MIN_N}
    if len(rows) >= 3:
        xs = [r["total"] for r, _ in rows]
        ys = [y for _, y in rows]
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        sxx = sum((x - mx) ** 2 for x in xs)
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx if sxx else 0.0
        result.update(slope=slope, intercept=my - slope * mx, r=_pearson(xs, ys))
        items = {k for r, _ in rows for k in r["items"]}
        result["item_r"] = {k: round(_pearson([r["items"].get(k, 0) for r, _ in rows], ys), 3)
                            for k in sorted(items)}
    if out_path:
        Path(out_path).write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def load(path):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
