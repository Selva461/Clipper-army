"""Property tests: one per class of bug fixed so far (Avles 30 Nov). Each draws hundreds of random inputs
and checks a rule that must ALWAYS hold. Needs `pip install hypothesis` (free, local); skipped without it."""
import json
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

hyp = pytest.importorskip("hypothesis")
from hypothesis import HealthCheck, given, settings  # noqa: E402
from hypothesis import strategies as st  # noqa: E402

from clipper import ahead, daily, lengthcap, packaging, radar, safety, schedule  # noqa: E402
from clipper.common import fmt_tc, parse_tc, read_json, write_json  # noqa: E402

FAST = settings(max_examples=150, deadline=None, suppress_health_check=[HealthCheck.too_slow])
words = st.text(alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"), max_codepoint=0x7f), min_size=1, max_size=9)
sentence = st.lists(words, min_size=1, max_size=18).map(" ".join)


# 1. bad timestamps (29 Nov): a time written out and read back is the same time
@FAST
@given(st.floats(min_value=0, max_value=200 * 3600, allow_nan=False))
def test_timecode_roundtrip(sec):
    assert abs(parse_tc(fmt_tc(sec)) - sec) <= 0.051


# 2. truncated state files (audit A5): whatever is saved reads back whole
@FAST
@given(st.recursive(st.none() | st.booleans() | st.integers() | st.text(max_size=20),
                    lambda c: st.lists(c, max_size=4) | st.dictionaries(st.text(max_size=8), c, max_size=4), max_leaves=12))
def test_write_json_reads_back(obj):
    p = Path(tempfile.mkdtemp()) / "s.json"
    write_json(p, obj)
    assert read_json(p) == obj
    assert not list(p.parent.glob(".*.tmp"))  # no temp file left behind


# 3. YouTube 59 s / platform length cap: never over the cap unless flagged, never cuts the stakes or
#    the reaction, and the cold-open flash survives (30 Nov)
@FAST
@given(lead=st.floats(1, 60), story=st.floats(1, 40), tail=st.floats(2, 30), cap=st.floats(12, 59),
       flash=st.booleans(), replay=st.booleans())
def test_length_cap(lead, story, tail, cap, flash, replay):
    a, stakes = 100.0, 100.0 + lead
    reaction = stakes + story
    segs = ([{"src_in": reaction, "src_out": reaction + 1, "replay": True, "flash": True}] if flash else []) \
        + [{"src_in": a, "src_out": reaction + tail}] \
        + ([{"src_in": reaction - 2, "src_out": reaction + 1, "replay": True, "speed": 0.5}] if replay else [])
    edl = {"segments": segs, "beats": [{"role": "stakes", "t": stakes}, {"role": "reaction", "t": reaction}]}
    lengthcap.cap(edl, cap)
    main = next(s for s in edl["segments"] if not s.get("flash"))
    total = sum(lengthcap._len(s) for s in edl["segments"])
    assert total <= cap + 0.06 or edl.get("_over_cap")
    assert main["src_in"] <= stakes - 0.3 + 1e-3 or main["src_in"] == a  # cut times are rounded to 1 ms
    assert main["src_out"] >= min(reaction + 1.5, reaction + tail) - 1e-3
    assert any(s.get("flash") for s in edl["segments"]) == flash


# 4. titles cut mid-word / streamer not named (28-30 Nov): <= limit, whole words, name in the first words
@FAST
@given(sentence)
def test_fit_title(text):
    t = packaging.fit_title(text, "IShowSpeed", "Speed")
    assert len(t) <= 60
    assert t.split()[0].rstrip(":") in ("Speed", "IShowSpeed") or "speed" in " ".join(t.lower().split()[:2])


# 5. Instagram caption shape (30 Nov): line 1 < 80 chars and names the streamer, one send line, <= 5 tags
@FAST
@given(hook=sentence, alt=sentence, tags=st.lists(words, max_size=12), idx=st.integers(0, 50))
def test_ig_caption(hook, alt, tags, idx):
    c, fam = packaging.ig_caption(hook, {"streamer": "Kai Cenat", "type": "funny"},
                                  "🎥 Kai Cenat on Twitch\n\n" + " ".join("#" + t for t in tags), alt=alt, idx=idx)
    first = c.split("\n")[0]
    assert len(first) < 80
    assert "kai" in first.lower() or "cenat" in first.lower()
    assert c.count("Send this") == 1
    assert c.count("#") <= 5
    assert "No context needed" not in c


# 6. slurs (standing rule 4): a masked text never still contains a slur
@FAST
@given(st.lists(st.sampled_from(safety.REJECT + safety.MASK + ["chat", "bro", "what", "nah"]), max_size=8).map(" ".join))
def test_mask_removes_every_slur(text):
    assert safety.slur(safety.mask(text)) is None
    assert safety._any.search(safety.mask(text)) is None


# 7. duplicates (30 Nov precheck): nothing within 60 s of a made moment, nothing gambling, nothing invented
@FAST
@given(st.lists(st.tuples(st.integers(0, 3), st.integers(0, 4000), st.sampled_from(["", "slots win", "big W"])),
                max_size=15), st.lists(st.tuples(st.integers(0, 3), st.integers(0, 140)), max_size=8))
def test_precheck(ms, done):
    moments = [{"vod_id": f"v{v}", "timestamp": fmt_tc(t), "crowd_titles": [title]} for v, t, title in ms]
    state = {"moments_done": [f"v{v}@{b}" for v, b in done]}
    out = daily.precheck(moments, state, [])
    assert all(m in moments for m in out)
    for m in out:
        src, _, b = daily.moment_key(m).rpartition("@")
        assert not any(f"{src}@{int(b) + d}" in state["moments_done"] for d in (-2, -1, 1, 2))
        assert "slots" not in m["crowd_titles"][0]


# 8. merit picks (29 Nov): never two picks from one stream within merge_gap_s, never over the hard cap
@FAST
@given(st.lists(st.tuples(st.sampled_from(["a", "b", "c"]), st.integers(0, 2), st.integers(0, 3000),
                          st.floats(0.1, 1e6)), min_size=1, max_size=25), st.integers(1, 12))
def test_pick_merit(rows, hard):
    ms = [{"streamer_key": s, "streamer": s, "source_kind": "crowd", "vod_id": f"{s}{v}", "timestamp": fmt_tc(t),
           "score": 1.0, "fame": {"views": views}} for s, v, t, views in rows]
    cfg = {"max_clips_per_day_hard": hard, "merge_gap_s": 90, "min_per_streamer": 2}
    out = daily.pick_merit(ms, cfg, target=hard)
    assert len(out) <= hard
    keys = [daily.moment_key(m) for m in out]
    assert len(keys) == len(set(keys))
    for i, m in enumerate(out):
        for n in out[i + 1:]:
            if m["vod_id"] == n["vod_id"]:
                assert abs(parse_tc(m["timestamp"]) - parse_tc(n["timestamp"])) >= 90


# 9. YouTube slots bunched (30 Nov): spread() is a reordering, ends first
@FAST
@given(st.lists(st.integers(), max_size=30, unique=True))
def test_spread(items):
    out = ahead.spread(items)
    assert sorted(out) == sorted(items)
    if len(items) > 2:
        assert out[:2] == [items[0], items[-1]]


# 10. Instagram night window across midnight (30 Nov): inside <=> a start is returned, and it is <= now
@FAST
@given(st.integers(0, 24 * 60 - 1), st.sampled_from([["23:00", "01:00"], ["23:00", "02:00"], ["04:30", "09:30"]]))
def test_window_start(minute, win):
    now = datetime(2026, 12, 1) + timedelta(minutes=minute)
    got = schedule.window_start(now, win)
    hm = now.strftime("%H:%M")
    inside = (win[0] <= hm <= win[1]) if win[0] < win[1] else (hm >= win[0] or hm <= win[1])
    assert (got is not None) == inside
    if got:
        assert got <= now and now - got <= timedelta(hours=24)


# 11. fake chat spikes (28 + 30 Nov): one person = one count per 5 s bin; sub/gift/raid notices never count
@FAST
@given(st.lists(st.tuples(st.floats(0, 299), st.sampled_from(["a", "b", "c", "d"]),
                          st.sampled_from(["KEKW", "W", "x gifted 5 subs", "is raiding with 300", "lol"])), max_size=80))
def test_chat_counts(msgs):
    sig = radar.chat_signals([{"t": t, "author": a, "text": x} for t, a, x in msgs], 300)
    real = {(int(t // 5), a) for t, a, x in msgs if not radar.NOTICE.search(x)}
    assert float(sig["_count"].v.sum()) == len(real)


# 12. one moment, many viewer clips (29 Nov clusters): every clip lands in exactly one group, views kept
@FAST
@given(st.lists(st.tuples(st.floats(0, 5000), st.floats(5, 60), st.integers(0, 10_000)), max_size=25))
def test_cluster_clips(cl):
    clips = [{"offset": o, "duration": d, "views": v, "title": "t", "url": f"u{i}"} for i, (o, d, v) in enumerate(cl)]
    out = radar.cluster_clips(clips)
    assert sum(g["n_clips"] for g in out) == len(clips)
    assert sorted(u for g in out for u in g["urls"]) == sorted(c["url"] for c in clips)
    assert all(g["t0"] <= g["t"] <= g["t1"] for g in out)


# 13. AI gate (30 Nov): output is a reordering of a subset, never loses more than half, never invents
@FAST
@given(st.integers(2, 12), st.lists(st.integers(-3, 15), max_size=15), st.dictionaries(st.integers(-3, 15).map(str),
                                                                                         st.just("x"), max_size=15))
def test_ai_gate(n, rank, drop):
    from unittest import mock
    ms = [{"streamer": f"s{i}"} for i in range(n)]
    with mock.patch("clipper.llm.available", return_value=True), \
         mock.patch("clipper.llm.ask", return_value=json.dumps({"rank": rank, "drop": drop})):
        out = daily.ai_gate(ms, [])
    assert all(m in ms for m in out) and len({id(m) for m in out}) == len(out)
    assert len(out) >= n - n // 2


# 14. clip counts on screen (Avles 30 Nov, "(4 people clipped it)"): no hook, cover or angle line shows a count
COUNT = r"\d+\s*people clipped|views on the clips|clipped this \d+|people watched the clips"
@FAST
@given(st.lists(sentence, max_size=4), st.integers(0, 10_000), st.floats(0, 1e7), st.sampled_from(["fresh", "archive"]))
def test_no_clip_counts(titles, clips, views, kind):
    import re
    from clipper import hooks, overlays
    m = {"streamer": "Jynxzi", "crowd_titles": titles, "type": "reaction", "source_kind": kind,
         "fame": {"clips": clips, "views": views}, "source_date": "2026-11-29"}
    texts = [o["text"] for o in hooks.options(m, use_llm=False)] + [t for t, _ in packaging.cover_candidates(m, "Jynxzi")] \
        + [overlays.auto_angle(m) or ""]
    assert not any(re.search(COUNT, t, re.IGNORECASE) for t in texts)


# 15. re-streamed TV sports (30 Nov, Man Utd v Brentford on Jynxzi): a league + "highlights" anywhere in the
#     titles is always caught before download; ordinary stream titles never are
SAFE = st.lists(st.sampled_from(["chat", "bro", "lost", "control", "Jynxzi", "ranked", "run", "4%", "swing",
                                 "clutch", "1v5", "reacts", "W", "insane", "cup"]), max_size=10).map(" ".join)
@FAST
@given(SAFE, SAFE, st.sampled_from(["Premier League", "NBA", "Champions League", "NFL", "LA LIGA"]),
       st.sampled_from(["HIGHLIGHTS", "full match", "watch party", "Highlight"]))
def test_tv_broadcast(a, b, league, shown):
    m = {"vod_id": "v1", "timestamp": "00:10:00", "crowd_titles": [f"{a} {league} {b} | {shown}"]}
    assert safety.tv_broadcast(f"{a} {league} {b} | {shown}")
    assert daily.precheck([m], {"moments_done": []}, []) == []
    assert safety.tv_broadcast(f"{a} {b}", f"{b} {a}") is None


# 16. hooks a stranger wouldn't get (30 Nov, "Jynxzi's bottom 4% Krillion run"): whatever the AI marks unclear
#     loses exactly UNCLEAR points, nothing is dropped, best first; a broken AI answer changes nothing
@FAST
@given(st.lists(st.floats(-5, 20), min_size=1, max_size=8), st.lists(st.integers(-2, 10), max_size=8),
       st.sampled_from(["ok", "garbage", "boom"]))
def test_stranger_check(scores, unclear, mode):
    from unittest import mock

    from clipper import hooks
    from clipper.common import ClipperError
    opts = [{"text": f"h{i}", "score": s, "why": []} for i, s in enumerate(sorted(scores, reverse=True))]
    reply = json.dumps({"unclear": {str(i): "slang" for i in unclear}}) if mode == "ok" else "no json here"
    with mock.patch("clipper.llm.available", return_value=True), \
         mock.patch("clipper.llm.ask", side_effect=ClipperError("down") if mode == "boom" else None, return_value=reply):
        out = hooks.stranger_check([dict(o) for o in opts])
    assert sorted(o["text"] for o in out) == sorted(o["text"] for o in opts)
    assert [o["score"] for o in out] == sorted((o["score"] for o in out), reverse=True)
    bad = {f"h{i}" for i in unclear if 0 <= i < len(opts)} if mode == "ok" else set()
    for o in out:
        was = next(p["score"] for p in opts if p["text"] == o["text"])
        assert abs(o["score"] - (was - hooks.UNCLEAR if o["text"] in bad else was)) < 0.011


# 17. capital letters (Avles 30 Nov, "1 of 1 ashtan genty" -> "1 of 1 Ashtan Genty"): the AI may only change
#     letter case, never a word or symbol, and never turn a hook into ALL CAPS
@FAST
@given(sentence, st.text(max_size=40), st.lists(st.booleans(), max_size=200))
def test_recase_only_changes_case(old, junk, flips):
    from clipper import hooks
    assert hooks.recase(old, junk).lower() == old.lower()
    cased = "".join(c.upper() if f else c for c, f in zip(old, flips + [False] * len(old)))
    got = hooks.recase(old, cased)
    assert got in (old, cased)
    letters = [c for c in got if c.isalpha()]
    if got != old and letters:
        assert sum(c.isupper() for c in letters) / len(letters) <= 0.6


# 18. same hook on every clip (Avles 30 Nov, "Pause the exact second LosPollosTV reacts"): no stock line is ever
#     offered, a template filled with only the name is dropped, and the AI hook that names the moment survives
@FAST
@given(st.lists(sentence, max_size=4), st.sampled_from(["funny", "shock", "reaction", "hype", None]),
       st.floats(0, 1), sentence)
def test_no_stock_hooks(titles, kind, replayed, moment):
    from clipper import hooks
    m = {"streamer": "LosPollosTV", "crowd_titles": titles, "type": kind, "fame": {"most_replayed": replayed}}
    for o in hooks.options(m, use_llm=False):
        assert not o["text"].lower().startswith(("pause the exact second", "the most rewatched"))
    tpl = "[who] said one line and chat lost it"
    assert hooks.broken_hook("LosPollosTV said one line and chat lost it", tpl, []) == "names no specific moment"
    assert hooks.broken_hook(f"LosPollosTV froze when {moment}", "[who] froze when [situation]", []) != \
        "names no specific moment"
    assert hooks.MAX_TEMPLATE_USES == 1


# 19. subtitles skipping shouted / mumbled speech (Avles 30 Nov; a screaming Kai clip: 0 words with the speech
#     filter, 20 without): when the filter keeps almost nothing, Whisper runs again without it; the result
#     never has fewer words, and normal clips are decoded once
@FAST
@given(st.floats(1, 300), st.integers(0, 400), st.integers(0, 400))
def test_decode_fallback(secs, n_vad, n_raw):
    import numpy as np

    from clipper import captions

    class Seg:
        def __init__(self, n):
            self.words = [object()] * n

    calls = []

    class Model:
        def transcribe(self, audio, vad_filter, **kw):
            calls.append(vad_filter)
            return [Seg(n_vad if vad_filter else n_raw)], None

    segs = captions._decode(Model(), np.zeros(int(secs * 16000), dtype=np.float32), None)
    got = sum(len(s.words) for s in segs)
    sparse = secs >= 5 and n_vad < captions.SPARSE * secs
    assert calls == ([True, False] if sparse else [True])
    assert got == (max(n_vad, n_raw) if sparse else n_vad)


# 20. storage reminder (Avles 30 Nov): size without .venv, measured at most once a day, warns at 15 GB,
#     never deletes a file
@FAST
@given(st.lists(st.integers(0, 5000), max_size=6), st.lists(st.integers(0, 5000), max_size=4))
def test_storage_check(sizes, venv_sizes):
    from clipper import daily
    root = Path(tempfile.mkdtemp())
    for i, n in enumerate(sizes):
        (root / "posts" / str(i)).mkdir(parents=True)
        (root / "posts" / str(i) / "v.mp4").write_bytes(b"x" * n)
    for i, n in enumerate(venv_sizes):
        (root / ".venv" / "lib").mkdir(parents=True, exist_ok=True)
        (root / ".venv" / "lib" / f"{i}.dll").write_bytes(b"x" * n)
    files = sorted(p for p in root.rglob("*") if p.is_file())
    rec = daily.storage_check(root, "2026-12-01")
    assert rec["gb"] == round(sum(sizes) / 1e9, 1) and rec["warn"] is False
    (root / "big.mp4").write_bytes(b"x" * 10)
    assert daily.storage_check(root, "2026-12-01") == rec  # same day: not measured again
    assert all(p.exists() for p in files)
    daily.STORAGE_WARN_GB, old = 0, daily.STORAGE_WARN_GB
    try:
        assert daily.storage_check(root, "2026-12-02")["warn"] is True
    finally:
        daily.STORAGE_WARN_GB = old
