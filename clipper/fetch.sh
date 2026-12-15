#!/usr/bin/env bash
# Fetch only each pick's section into sources/<id>.mp4. Run where yt-dlp is installed (your laptop).
# Needs: yt-dlp and ffmpeg. Adds 0 s padding; widen start/end in picks.json if a moment needs more room.
set -euo pipefail
cd "$(dirname "$0")"
python3 - <<'PY' | while IFS=$'\t' read -r id url start end; do
import json
for p in json.load(open("picks.json")):
    print(p["id"], p["url"], p["start"], p["end"], sep="\t")
PY
  yt-dlp -f "bv*[height<=1080]+ba/b" --download-sections "*${start}-${end}" --force-keyframes-at-cuts \
    --merge-output-format mp4 -o "sources/${id}.%(ext)s" "$url"
done
