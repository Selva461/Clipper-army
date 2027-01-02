"""`fetch` + `learn`: the copy-human-taste loop.

learn = outliers (viral clips of your streamers) -> original stream + timestamp -> download clip + source window
        -> Edit DNA (what the human editor did) -> taste profile (what the cutter copies).
Run it weekly; the daily autopilot picks up the new taste profile automatically.
"""
from __future__ import annotations

from argparse import Namespace
from pathlib import Path

from .common import DATA_DIR, ClipperError, read_json, slug, write_json


def fetch(stream: dict, clip_url: str, out_dir: Path, before: float = 10.0, after: float = 90.0) -> dict:
    """Download the viral clip + the matching source window (only that window of the VOD)."""
    from .media import download
    if not stream.get("stream_url") or stream.get("timestamp_sec") is None:
        raise ClipperError("stream info has no stream_url/timestamp (run find-stream first)")
    out_dir.mkdir(parents=True, exist_ok=True)
    a = max(0.0, stream["timestamp_sec"] - before)
    clip = download(clip_url, out_dir / "clip")
    src = download(stream["stream_url"], out_dir / "source", section=(a, stream["timestamp_sec"] + after))
    meta = {"clip_url": clip_url, "clip_file": str(clip), "source_file": str(src), "file_offset_sec": a,
            "stream_url": stream["stream_url"], "timestamp": stream.get("timestamp"), "streamer": stream.get("streamer")}
    write_json(out_dir / "meta.json", meta)
    return meta


def add_fetch_args(p) -> None:
    p.add_argument("--stream", required=True, help="JSON written by find-stream")
    p.add_argument("--clip-url", help="viral clip URL (default: the one stored by find-stream --from-csv)")
    p.add_argument("--before", type=float, default=10.0)
    p.add_argument("--after", type=float, default=90.0)
    p.add_argument("--out", help="folder (default data/clips/<slug>)")


def run_fetch(args) -> dict:
    st = read_json(args.stream)
    st = st[0] if isinstance(st, list) else st
    url = args.clip_url or st.get("clip_url")
    if not url:
        raise ClipperError("No clip URL: pass --clip-url")
    out = Path(args.out) if args.out else DATA_DIR / "clips" / slug(st.get("caption") or url)
    meta = fetch(st, url, out, args.before, args.after)
    print(f"  clip   {meta['clip_file']}\n  source {meta['source_file']} (starts at stream {meta['file_offset_sec']:.1f}s)")
    return meta


def add_learn_args(p) -> None:
    p.add_argument("--search", default=None,
                   help="what to look for (hashtags / search terms); default: your daily.json streamers' names")
    p.add_argument("--platforms", default="tiktok,instagram,youtube")
    p.add_argument("--per-search", type=int, default=100)
    p.add_argument("--top", type=int, default=10, help="how many top outliers to study")
    p.add_argument("--llm", action="store_true", help="add Claude's beat-by-beat 'why' to each DNA")


def run_learn(args) -> dict:
    from .edit_dna import extract
    from .llm import available
    from .outlier_finder import run as outliers
    from .stream_finder import find_stream
    from .taste import build_profile
    if not args.search:
        from .common import load_config
        streamers, daily = load_config("streamers.json"), load_config("daily.json")
        args.search = ",".join(streamers[k].get("display", k).replace(" ", "").lower()
                               for k in daily.get("streamers", []) if k in streamers) or "streamer clips"
        print(f"  learning from top clips of: {args.search}")
    rows = outliers(Namespace(urls=None, input=None, dataset=None, search=args.search, platforms=args.platforms,
                              kick_channels=None, per_search=args.per_search, keywords="", baseline_posts=30,
                              baseline="median", min_age_hours=1.0, crazy=5.0, now=None,
                              out=str(DATA_DIR / "outliers.csv"), top=args.top))
    studied = []
    for r in rows[: args.top]:
        folder = DATA_DIR / "clips" / slug(f"{r['platform']}-{r['creator']}-{r['caption'][:30]}")
        if (folder / "edit_dna.json").exists():
            studied.append(str(folder / "edit_dna.json"))
            continue
        try:
            st = find_stream(r["caption"], r["creator"], posted_at=r["posted_at_utc"], clip_url=r["url"], refine=True)
            if not st.get("stream_url") or st.get("timestamp_sec") is None:
                print(f"  - skip (stream not found): {r['caption'][:60]}")
                continue
            meta = fetch(st, r["url"], folder)
            extract(meta["clip_file"], meta["source_file"], meta["file_offset_sec"], llm=args.llm and available(),
                    out_dir=folder)
            studied.append(str(folder / "edit_dna.json"))
            print(f"  + learned from {r['url']}")
        except ClipperError as e:
            print(f"  - skip {r['url']}: {e}")
    prof = build_profile(studied)
    write_json(DATA_DIR / "taste_profile.json", prof)
    print(f"\n  taste profile from {prof['clips']} clip(s) -> data/taste_profile.json")
    return prof
