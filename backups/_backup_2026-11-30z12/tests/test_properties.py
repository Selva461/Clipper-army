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
