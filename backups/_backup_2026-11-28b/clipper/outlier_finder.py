"""PART 1 — Outlier Finder (TikTok, Instagram Reels, YouTube Shorts, Kick clips).

    Plays Per Hour (PPH) = views / hours since posted
    Outlier Score        = PPH / creator baseline PPH
    CRAZY OUTLIER        = Outlier Score > 5x  (threshold configurable)

Baseline = the creator's *other* recent posts on the same platform (the clip itself is left
out, so an outlier can't shrink its own score). Default = median, not mean: one viral post
drags a creator's mean up and hides every other outlier. --baseline mean gives the exact
"average" formula. Each platform counts views its own way, which is fine here because a clip
is only ever compared with the same creator on the same platform.

Known bias of PPH: views pile up fastest in the first hours, so a 6-hour-old clip shows a
higher PPH than it will at 6 days. Young clips get a note; the `views_multiple` column
(views / creator median views) is the slower, age-proof check.
"""
from __future__ import annotations

import csv
import io
import json
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .common import DATA_DIR, ClipperError, env, iso, mean, median, parse_dt, read_json, slug, utcnow, write_json
from .platforms import CLIP_PLATFORMS, Post, clip_platform_of, clip_source, normalize_row, post_to_row

# re-exported for tests / other modules
normalize = normalize_row


@dataclass
class Scored:
    post: Post
    hours: float
    pph: float
    baseline_pph: float | None
    baseline_n: int
    outlier: float | None
    views_multiple: float | None
    flag: str = ""
    notes: list[str] = field(default_factory=list)


# -------------------------------------------------------------------------- inputs
def load_items_file(path: str | Path) -> list[dict]:
    p = Path(path)
    if not p.exists():
        raise ClipperError(f"Input file not found: {p}")
    text = p.read_text(encoding="utf-8-sig")
    if p.suffix.lower() == ".csv":
        return list(csv.DictReader(io.StringIO(text)))
    try:
        if p.suffix.lower() in (".jsonl", ".ndjson"):
            return [json.loads(line) for line in text.splitlines() if line.strip()]
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise ClipperError(f"{p} is not valid JSON ({e}). Export the Apify dataset as JSON or CSV.") from None
    if isinstance(data, dict):
        data = data.get("items") or data.get("data") or [data]
    return list(data)


def read_urls(path: str | Path) -> list[str]:
    urls = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            urls.append(line.split()[0])
    return urls


def dedupe(posts: list[Post]) -> tuple[list[Post], int]:
    out, seen, skipped = [], set(), 0
    for p in posts:
        if not p or p.views is None or p.posted_at is None or not p.creator:
            skipped += 1
            continue
        if p.key not in seen:
            seen.add(p.key)
            out.append(p)
    return out, skipped


def to_posts(rows: list[dict]) -> tuple[list[Post], int]:
    return dedupe([normalize_row(r) for r in rows])


class Sources:
    """Lazily-built platform adapters (so a TikTok-only run never needs a YouTube key)."""

    def __init__(self):
        self._apify, self._src = None, {}

    @property
    def apify(self):
        if self._apify is None:
            from .apify import Apify
            self._apify = Apify()
        return self._apify

    def get(self, platform: str):
        if platform not in self._src:
            self._src[platform] = clip_source(platform, self.apify if platform in ("tiktok", "instagram") else None)
        return self._src[platform]


def collect_posts(args, srcs: Sources) -> tuple[list[Post], int]:
    posts: list[Post] = []
    rows: list[dict] = []
    for f in args.input or []:
        rows += load_items_file(f)
    for ds in args.dataset or []:
        rows += srcs.apify.dataset_items(ds)
    posts += [normalize_row(r) for r in rows]
    if args.urls:
        by_plat: dict[str, list[str]] = defaultdict(list)
        for u in read_urls(args.urls):
            plat = clip_platform_of(u)
            if plat:
                by_plat[plat].append(u)
            else:
                print(f"  skipping unsupported URL: {u}")
        for plat, urls in by_plat.items():
            posts += srcs.get(plat).by_urls(urls)
    terms = [t.strip() for t in (args.search or "").split(",") if t.strip()]
    platforms = [p.strip() for p in args.platforms.split(",") if p.strip()]
    if terms:
        for plat in platforms:
            if plat in ("tiktok", "instagram", "youtube"):
                posts += srcs.get(plat).search(terms, args.per_search)
    if args.kick_channels:
        posts += srcs.get("kick").search([c.strip() for c in args.kick_channels.split(",") if c.strip()], args.per_search)
    return dedupe(posts)


# ------------------------------------------------------------------------ baselines
def baselines_from_input(posts: list[Post]) -> dict[tuple[str, str], list[Post]]:
    by: dict[tuple[str, str], list[Post]] = defaultdict(list)
    for p in posts:
        by[(p.platform, p.creator)].append(p)
    return by


def fetch_baselines(posts: list[Post], n: int, srcs: Sources, cache_dir: Path,
                    ttl_hours: float = 12.0) -> dict[tuple[str, str], list[Post]]:
    """Each creator's recent posts (cached as JSON rows so re-runs don't pay twice)."""
    out: dict[tuple[str, str], list[Post]] = {}
    need: dict[str, list[str]] = defaultdict(list)
    now = utcnow().timestamp()
    for plat, creator in sorted({(p.platform, p.creator) for p in posts}):
        cache = cache_dir / f"baseline_{plat}_{slug(creator)}.json"
        if cache.exists() and now - cache.stat().st_mtime < ttl_hours * 3600:
            out[(plat, creator)], _ = to_posts(read_json(cache))
        else:
            need[plat].append(creator)
    for plat, creators in need.items():
        print(f"  baseline: up to {n} recent posts for {len(creators)} {plat} creator(s)")
        try:
            got = srcs.get(plat).creator_recent(creators, n)
        except ClipperError as e:
            print(f"  ! {plat} baseline failed ({e}); using posts from your input for those creators")
            got = {}
        for creator in creators:
            posts_c = got.get(creator, [])
            write_json(cache_dir / f"baseline_{plat}_{slug(creator)}.json", [post_to_row(p) for p in posts_c])
            out[(plat, creator)] = posts_c
    return out


# --------------------------------------------------------------------------- scoring
def hours_since(posted_at: datetime, now: datetime, min_age_h: float) -> float:
    return max((now - posted_at).total_seconds() / 3600.0, min_age_h)


def score_posts(posts: list[Post], baselines: dict[tuple[str, str], list[Post]], now: datetime, *,
                method: str = "median", min_age_h: float = 1.0, crazy: float = 5.0) -> list[Scored]:
    agg = median if method == "median" else mean
    rows: list[Scored] = []
    for p in posts:
        hours = hours_since(p.posted_at, now, min_age_h)
        pph = p.views / hours
        base = [q for q in baselines.get((p.platform, p.creator), [])
                if q.key != p.key and q.views is not None and q.posted_at is not None]
        base_pph = agg(q.views / hours_since(q.posted_at, now, min_age_h) for q in base)
        base_views = median(q.views for q in base)
        outlier = pph / base_pph if base_pph else None
        views_multiple = p.views / base_views if base_views else None
        notes = []
        if hours < 24:
            notes.append("young (<24h): PPH runs hot, re-check at 48h+")
        if not base:
            notes.append("no baseline posts")
        elif len(base) < 5:
            notes.append(f"thin baseline (n={len(base)})")
        flag = "CRAZY OUTLIER" if outlier is not None and outlier > crazy else ""
        rows.append(Scored(p, hours, pph, base_pph, len(base), outlier, views_multiple, flag, notes))
    rows.sort(key=lambda r: (r.outlier is None, -(r.outlier or 0.0)))
    return rows


# --------------------------------------------------------------------------- output
COLUMNS = ["rank", "flag", "outlier_score", "plays_per_hour", "creator_baseline_pph", "baseline_method",
           "baseline_n", "views_multiple", "platform", "creator", "creator_name", "views", "likes", "comments",
           "shares", "posted_at_utc", "hours_since_posted", "duration_s", "caption", "url", "views_field", "notes"]


def _r(x, nd):
    return None if x is None else round(x, nd)


def to_rows(scored: list[Scored], method: str) -> list[dict]:
    rows = []
    for i, s in enumerate(scored, 1):
        p = s.post
        rows.append({
            "rank": i, "flag": s.flag, "outlier_score": _r(s.outlier, 2), "plays_per_hour": _r(s.pph, 1),
            "creator_baseline_pph": _r(s.baseline_pph, 1), "baseline_method": method, "baseline_n": s.baseline_n,
            "views_multiple": _r(s.views_multiple, 2), "platform": p.platform, "creator": p.creator,
            "creator_name": p.creator_name or p.creator, "views": p.views, "likes": p.likes, "comments": p.comments,
            "shares": p.shares, "posted_at_utc": iso(p.posted_at), "hours_since_posted": _r(s.hours, 2),
            "duration_s": p.duration_s, "caption": " ".join(p.caption.split()), "url": p.url,
            "views_field": p.views_field, "notes": "; ".join(s.notes),
        })
    return rows


def write_csv(rows: list[dict], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    return path


def print_summary(rows: list[dict], top: int) -> None:
    print(f"\n{'#':>3}  {'score':>7}  {'flag':13}  {'plays/h':>10}  {'platform':9}  {'creator':18}  {'views':>11}  caption")
    for r in rows[:top]:
        score = f"{r['outlier_score']:.1f}x" if r["outlier_score"] is not None else "n/a"
        print(f"{r['rank']:>3}  {score:>7}  {r['flag']:13}  {r['plays_per_hour']:>10,.0f}  {r['platform']:9}  "
              f"{'@' + r['creator_name'][:17]:18}  {r['views']:>11,}  {r['caption'][:55]}")


# ------------------------------------------------------------------------------ cli
def add_args(p) -> None:
    g = p.add_argument_group("inputs (combine any)")
    g.add_argument("--urls", help="text file of clip URLs: TikTok, Instagram Reels, YouTube Shorts, Kick clips")
    g.add_argument("--input", action="append", help="export you already have (.json/.jsonl/.csv); repeatable")
    g.add_argument("--dataset", action="append", help="Apify dataset ID; repeatable")
    g.add_argument("--search", "--hashtags", dest="search",
                   help="discover clips, e.g. 'kaicenat,ishowspeed' (TikTok/IG hashtags, YouTube Shorts search)")
    g.add_argument("--platforms", default="tiktok,instagram,youtube",
                   help=f"for --search; any of {','.join(CLIP_PLATFORMS[:3])}")
    g.add_argument("--kick-channels", help="Kick has no hashtags: top recent clips of these channels, e.g. 'xqc'")
    g.add_argument("--per-search", "--per-hashtag", dest="per_search", type=int, default=100,
                   help="results per search term/channel (Apify cost and YouTube quota scale with this)")
    p.add_argument("--keywords", default="", help="keep only captions containing one of these, e.g. 'kai cenat,kaicenat'")
    p.add_argument("--baseline-posts", type=int, default=30,
                   help="recent posts per creator for the baseline (0 = only posts in your input)")
    p.add_argument("--baseline", choices=["median", "mean"], default="median")
    p.add_argument("--min-age-hours", type=float, default=1.0, help="floor for 'hours since posted' (avoids /0)")
    p.add_argument("--crazy", type=float, default=5.0, help="CRAZY OUTLIER threshold (score must be greater)")
    p.add_argument("--now", help="override 'now' (ISO time) for reproducible runs")
    p.add_argument("--out", default=str(DATA_DIR / "outliers.csv"))
    p.add_argument("--top", type=int, default=15)


def run(args) -> list[dict]:
    if not (args.input or args.dataset or args.urls or args.search or args.kick_channels):
        raise ClipperError("Give an input: --urls FILE, --input EXPORT, --dataset ID, --search TERMS or --kick-channels")
    now = parse_dt(args.now) if args.now else utcnow()
    srcs = Sources()
    posts, skipped = collect_posts(args, srcs)
    if args.keywords:
        kws = [k.strip().lower() for k in args.keywords.split(",") if k.strip()]
        posts = [p for p in posts if any(k in p.caption.lower() for k in kws)]
    print(f"  {len(posts)} posts kept ({skipped} skipped: missing views/date/creator, or error rows)")
    if not posts:
        raise ClipperError("No usable posts. Each needs views, a posted time and a creator.")

    baselines = baselines_from_input(posts)
    if args.baseline_posts > 0:
        fetchable = [p for p in posts if p.platform != "tiktok" and p.platform != "instagram" or env("APIFY_TOKEN")]
        if len(fetchable) < len(posts):
            print("  ! APIFY_TOKEN not set -> TikTok/Instagram baselines use only posts in your input")
        fetched = fetch_baselines(fetchable, args.baseline_posts, srcs, DATA_DIR / "cache")
        for key, extra in fetched.items():  # merge: input posts count too
            have = {q.key for q in baselines.get(key, [])}
            baselines.setdefault(key, []).extend(q for q in extra if q.key not in have)

    scored = score_posts(posts, baselines, now, method=args.baseline, min_age_h=args.min_age_hours, crazy=args.crazy)
    rows = to_rows(scored, args.baseline)
    out = write_csv(rows, Path(args.out))
    write_json(out.with_suffix(".json"), {"generated_at": iso(now), "baseline": args.baseline, "rows": rows})
    print_summary(rows, args.top)
    print(f"\n  wrote {out}  ({len(rows)} rows, {sum(1 for r in rows if r['flag'])} CRAZY OUTLIER)")
    return rows
