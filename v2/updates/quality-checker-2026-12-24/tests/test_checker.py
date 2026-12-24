"""The quality checker: it must catch every kind of bad video we know, let a good one through, and never forget a mistake."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

V2 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V2))
from checker import gate, lessons, rules, watch, words  # noqa: E402
from checker.measure import measure  # noqa: E402

# a camera gliding over big soft shapes: always moving, nothing flashing. {t} is replaced to break the timing.
SCENE = "geq=r='128+90*sin((X+{t}*40)/37)':g='128+80*sin((Y+{t}*25)/53)':b='110+60*sin((X+Y+{t}*30)/71)'"
VOICE = "aevalsrc='0.25*sin(2*PI*220*t)*(0.6+0.4*sin(2*PI*3*t))':s=48000"


def film(path: Path, secs=6, filters="", t="T", size="1080x1920", audio=VOICE, af="", mute="") -> Path:
    """A small scene enlarged to full size, so a test video takes about a second to make."""
    w, h = (int(x) for x in size.split("x"))
    chain = ",".join(x for x in (SCENE.format(t=t), "format=yuv420p", filters, f"scale={w}:{h}") if x)
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=s={w // 12}x{h // 12}:r=30:d={secs}", "-f", "lavfi", "-i", f"{audio}:d={secs}",
                    "-vf", chain, "-af", ",".join(x for x in (mute and f"volume=0:enable='{mute}'", "loudnorm=I=-14:TP=-2", af) if x), "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-ar", "48000",
                    "-shortest", str(path)], check=True)
    return path


def stops(m: dict) -> set:
    return {f.rule for f in rules.picture(m) + rules.sounds(m) if f.block}


@pytest.fixture(scope="module")
def good(tmp_path_factory):
    return film(tmp_path_factory.mktemp("good") / "final.mp4")


def test_a_good_video_passes_every_measurement(good):
    m = measure(good)
    assert stops(m) == set()
    assert m["cuts"] == [] and m["stutters"] == [] and m["motion"] > 3


@pytest.mark.parametrize("rule, made", [
    ("black", dict(filters="drawbox=c=black:t=fill:enable='between(t,2,2.5)'")),
    ("frozen", dict(t="if(lt(T,2),T,if(lt(T,4),2,T-2))")),
    ("flashing", dict(filters="eq=brightness='if(between(t,1,4)*lt(mod(t,0.2),0.1),0.5,-0.3)':eval=frame")),
    ("wrong_frame", dict(filters="negate=enable='eq(n,60)+eq(n,100)'")),
    ("stutter", dict(t="floor(T*25)/25")),                                    # what happened to sample_ptd_035
    ("dead_picture", dict(t="T*0.02")),                                       # what happened to film_gaugamela_family
    ("size", dict(size="720x1280")),
    ("loudness", dict(af="volume=-12dB")),
    ("silence", dict(mute="between(t,2,5)")),
    ("silence", dict(mute="gt(t,2)")),                                        # silent to the very end is no ending
    ("black", dict(filters="drawbox=c=black:t=fill:enable='gt(t,3)'")),
    ("late_sound", dict(mute="lt(t,1)")),
])
def test_each_bad_video_is_stopped_for_its_own_reason(tmp_path, rule, made):
    assert rule in stops(measure(film(tmp_path / "final.mp4", **made)))


def test_cuts_are_found_and_are_not_faults(tmp_path):
    m = measure(film(tmp_path / "final.mp4", filters="hue=h=120:enable='between(t,2,4)'"))
    assert m["cuts"] == pytest.approx([2, 4], abs=0.05) and stops(m) == set()


def test_a_file_that_is_no_video_says_so(tmp_path):
    (tmp_path / "final.mp4").write_bytes(b"not a video")
    with pytest.raises(RuntimeError):
        measure(tmp_path / "final.mp4")


# ------------------------------------------------------------------------------------ narration and captions
def spoken(text: str, start=0.2, each=0.35) -> list[dict]:
    return [{"start": start + i * each, "end": start + i * each + 0.3, "text": w} for i, w in enumerate(text.split())]


LINE = "Two hundred chariots are racing at you with blades on the wheels"


def cue(text=LINE, start=0.2, end=4.6) -> dict:
    return {"start": start, "end": end, "text": text}


def test_right_words_with_numbers_and_foreign_names_are_understood():
    got = words.heard([cue("Two hundred riders follow Thorismund home")], spoken("200 riders follow Torismund home"))
    assert got["understood"] == 1.0 and got["lost"] == []


def test_a_missing_stretch_of_narration_is_found_with_its_time():
    got = words.heard([cue(), cue("Alexander walks off the flat ground", 5, 8)], spoken(LINE))
    assert got["lost"] == [{"at": 5, "words": "alexander walks off the flat ground"}]


@pytest.mark.parametrize("written, voice, rule", [
    ([cue("Blades turn on the wheels")], spoken("Blades turn on the wheels", start=1.2), "captions_off"),
    ([cue()], spoken(LINE, each=0.12), "too_fast"),
    ([cue()], spoken("noise covers what he says about it all today"), "unclear_voice"),
    ([cue(end=0.9), cue(start=1, end=1.8), cue(start=2, end=2.7)], spoken(LINE), "quick_captions"),
    ([cue(), cue(start=3, end=8)], spoken(LINE), "caption_overlap"),
    ([cue(end=30)], spoken(LINE), "captions_past_end"),
    ([cue()], spoken(LINE, start=2.5), "late_voice"),
    ([cue()], [], "no_voice"),
])
def test_narration_faults_stop_the_video(written, voice, rule):
    found = rules.speech(words.pace(voice), words.heard(written, voice), words.reading(written), 10, False)
    assert rule in {f.rule for f in found if f.block}


def test_good_narration_has_no_stops():
    found = rules.speech(words.pace(spoken(LINE)), words.heard([cue()], spoken(LINE)), words.reading([cue()]), 10, False)
    assert [f for f in found if f.block] == []


def test_srt_is_read(tmp_path):
    (tmp_path / "c.srt").write_text("1\n00:00:00,150 --> 00:00:04,523\nTwo hundred\nchariots\n\n2\n00:01:04,000 --> 00:01:05,500\nGo.\n", encoding="utf-8")
    assert words.cues(tmp_path / "c.srt") == [{"start": 0.15, "end": 4.523, "text": "Two hundred chariots"}, {"start": 64.0, "end": 65.5, "text": "Go."}]


# ------------------------------------------------------------------------------------ gate, bar and the mistakes list
class FakeGemini:
    """Answers as told and counts the calls."""
    overall, found, yes, agrees, answered, busy = [8.0], [], [], True, "he steps aside", False
    parts = {}

    def __init__(self, path, seconds):
        type(self).calls = []

    def __enter__(self):
        if self.busy:
            raise watch.Busy("429 PerDay")
        return self

    def __exit__(self, *_):
        pass

    def rate(self):
        n = self.calls.count("rate")
        self.calls.append("rate")
        return {"story": 8.0, "animation": 7.0, **self.parts, "overall": self.overall[min(n, len(self.overall) - 1)], "fixes": ["more weight"], "worst": []}

    def faults(self, asked):
        self.calls.append("faults")
        type(self).asked = [x["id"] for x in asked]
        return {"faults": self.found, "lessons": [{"id": i, "seen": "yes", "at": 2.0} for i in self.yes], "asked": "?", "answered": self.answered}

    def confirm(self, claims):
        self.calls.append("confirm")
        return [self.agrees for _ in claims]


def gemini(**over):
    return type("G", (FakeGemini,), over)


@pytest.fixture
def desk(tmp_path, good):
    """A video folder, and copies of the list and the bar that a test may change."""
    folder = tmp_path / "emperors" / "001"
    folder.mkdir(parents=True)
    (folder / "final.mp4").write_bytes(good.read_bytes())
    (folder / "meta.json").write_text(json.dumps({"title": "One Step"}), encoding="utf-8")
    (tmp_path / "lessons.json").write_text(json.dumps(lessons.load()), encoding="utf-8")
    (tmp_path / "bar.json").write_text(json.dumps({"bar": 7.0, "goal": 9.0, "recent": []}), encoding="utf-8")

    def judge(g, **kw):
        return gate.judge(folder, "emperors", gemini=g, lessons_file=tmp_path / "lessons.json", bar_file=tmp_path / "bar.json", **kw)
    judge.folder, judge.list, judge.bar = folder, lambda: lessons.load(tmp_path / "lessons.json"), lambda: gate.bar(tmp_path / "bar.json")
    return judge


def fault(**over):
    return {"at": 2.0, "area": "motion", "what": "The horse turns inside out.", "question": "Does an animal turn inside out?", "severity": 3, **over}


def test_a_good_video_passes_and_is_not_checked_twice(desk):
    g = gemini()
    assert desk(g)["answer"] == "pass"
    assert g.calls == ["faults", "rate"]
    assert desk(gemini(overall=[1.0]))["answer"] == "pass"                    # the kept answer, no new call


def test_a_redrawn_video_is_checked_again(desk, tmp_path):
    desk(gemini(overall=[3.0]))
    film(desk.folder / "final.mp4", secs=5)
    assert gate.answer(desk.folder) is None
    assert desk(gemini())["answer"] == "pass"


def test_a_low_score_fails_and_says_what_to_fix_first(desk):
    r = desk(gemini(overall=[5.0]))
    assert r["answer"] == "fail" and "the bar is 7" in r["why"][0] and "more weight" in r["why"][0]


def test_a_score_near_the_bar_is_asked_twice_and_the_middle_counts(desk):
    g = gemini(overall=[6.5, 7.5])
    r = desk(g)
    assert g.calls.count("rate") == 2 and r["score"] == 7.0 and r["answer"] == "pass"


def test_one_terrible_part_fails_a_good_video(desk):
    assert desk(gemini(parts={"sound": 2.0}))["why"] == ["too weak: sound 2"]


def test_a_known_mistake_stops_the_video_and_is_counted(desk):
    r = desk(gemini(yes=["floating-head"]))
    assert r["answer"] == "fail" and r["why"][0].startswith("KNOWN MISTAKE AGAIN: Darius's head")
    assert next(x for x in desk.list() if x["id"] == "floating-head")["caught"] == 1


def test_a_mistake_gemini_does_not_see_on_a_second_look_does_not_stop_the_video(desk):
    r = desk(gemini(yes=["floating-head"], found=[fault()], agrees=False))
    assert r["answer"] == "pass" and len(desk.list()) == len(lessons.load())


def test_a_new_mistake_is_written_down_and_asked_about_from_then_on(desk):
    assert desk(gemini(found=[fault()]))["answer"] == "fail"
    new = desk.list()[-1]
    assert new["ask"] == "Does an animal turn inside out?" and new["state"] == "watching" and new["where"] == "emperors"
    film(desk.folder / "final.mp4", secs=5)
    g = gemini(yes=[new["id"]])
    assert desk(g)["why"][0].startswith("KNOWN MISTAKE AGAIN") and new["id"] in g.asked


def test_small_faults_are_noted_but_do_not_stop_the_video(desk):
    r = desk(gemini(found=[fault(severity=2)]))
    assert r["answer"] == "pass" and "inside out" in r["found"][-1]["text"]


@pytest.mark.parametrize("answered, answer", [("", "fail"), ("He stepped aside.", "pass")])
def test_an_unanswered_opening_question_stops_the_video(desk, answered, answer):
    assert desk(gemini(yes=["promise-without-answer"], answered=answered))["answer"] == answer


def test_when_gemini_is_busy_the_video_waits_and_the_measuring_is_kept(desk, monkeypatch):
    assert desk(gemini(busy=True))["answer"] == "wait"
    monkeypatch.setattr(gate, "measure", lambda _: pytest.fail("measured twice"))
    assert desk(gemini())["answer"] == "pass"


def test_when_only_the_score_is_missing_the_faults_are_not_asked_again(desk):
    class NoScore(FakeGemini):
        found = [fault(severity=2)]

        def rate(self):
            raise watch.Busy("429")
    r = desk(NoScore)
    assert r["answer"] == "wait" and r["looked"]
    g = gemini()
    r = desk(g)
    assert g.calls == ["rate"] and r["answer"] == "pass" and "inside out" in r["found"][-1]["text"]


def test_a_stopped_video_does_not_use_up_a_score(desk):
    g = gemini(yes=["floating-head"])
    assert desk(g)["answer"] == "fail" and "rate" not in g.calls


def test_when_one_model_has_reached_its_limit_the_next_one_looks():
    asked = []

    class Api:
        API = "http://x"

        def call(self, method, url, data=None, headers=None, tries=5):
            asked.append(url.split("/")[-1].split(":")[0])
            if len(asked) < 3:
                raise RuntimeError("Gemini answered 429")
            return b'{"candidates": [{"content": {"parts": [{"text": "{\\"ok\\": 1}"}]}}]}', {}
    g = object.__new__(watch.Gemini)
    g.api = Api()
    assert g._ask([], {}) == {"ok": 1} and asked == list(watch.EYES[:3])
    Api.call = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Gemini answered 503"))
    with pytest.raises(watch.Busy, match=watch.EYES[-1]):
        g._ask([], {})


def test_a_broken_file_never_reaches_gemini(desk):
    film(desk.folder / "final.mp4", size="720x1280")
    g = gemini(busy=True)
    assert desk(g)["answer"] == "fail"


def test_a_measured_lesson_is_called_a_known_mistake(desk):
    film(desk.folder / "final.mp4", t="floor(T*25)/25")
    assert desk(gemini())["why"][0].startswith("KNOWN MISTAKE AGAIN: the motion stutters")


def test_an_experiment_gets_room_under_the_bar_but_not_for_known_mistakes(desk):
    (desk.folder / "meta.json").write_text(json.dumps({"title": "x", "test": "chain shape"}), encoding="utf-8")
    assert desk(gemini(overall=[6.2]))["answer"] == "pass"
    film(desk.folder / "final.mp4", secs=5)
    assert desk(gemini(yes=["floating-head"]))["answer"] == "fail"


def test_the_bar_only_moves_up_and_stops_at_the_goal(tmp_path):
    f = tmp_path / "bar.json"
    f.write_text(json.dumps({"bar": 8.5, "goal": 9.0, "recent": []}), encoding="utf-8")
    for s in (9, 9, 8.6, 9, 9):
        gate.raise_bar(s, f)
    assert gate.bar(f)["bar"] == 8.5
    for s in [9.5] * 12:
        gate.raise_bar(s, f)
    assert gate.bar(f)["bar"] == 9.0


def test_an_ok_from_a_person_counts_as_a_pass(desk):
    desk(gemini(overall=[5.0]))
    gate.approve(desk.folder)
    assert gate.answer(desk.folder)["answer"] == "pass"


def test_every_lesson_on_the_list_can_be_checked():
    names = {f"{m}" for m in (V2 / "checker" / "rules.py").read_text(encoding="utf-8").split('"')}
    all_ = lessons.load()
    assert len({x["id"] for x in all_}) == len(all_)
    for x in all_:
        assert bool(x.get("ask")) != bool(x.get("rule")) and x["state"] in ("active", "watching")
        assert x.get("rule", "black") in names, f"{x['id']}: no rule called {x['rule']}"


def test_a_lesson_needs_a_way_to_check_it_and_is_kept_once():
    all_ = []
    with pytest.raises(ValueError):
        lessons.add(all_, "It looked bad")
    a = lessons.add(all_, "Floating sword", ask="Does a sword float?")
    assert lessons.add(all_, "Sword in the air", ask="Does a sword float?") is a and len(all_) == 1


def test_gemini_requests_have_the_right_shape(tmp_path):
    """The second look sends short clips with many pictures a second; times outside the video are dropped."""
    sent = []

    class Api:
        API, MODEL = "http://x", "m"

        def call(self, method, url, data=None, headers=None, tries=5):
            sent.append(json.loads(data))
            said = {"clips": [{"clip": 1, "really": "", "true": "yes"}, {"clip": 2, "really": "", "true": "unsure"}]} if len(sent) == 2 else \
                {"faults": [fault(), fault(at=99)], "lessons": [], "asked": "", "answered": ""}
            return json.dumps({"candidates": [{"content": {"parts": [{"text": json.dumps(said)}]}}]}).encode(), {}
    g = object.__new__(watch.Gemini)
    g.path, g.seconds, g.api, g.file = tmp_path, 30, Api(), {"uri": "u", "name": "n"}
    assert [f["at"] for f in g.faults(lessons.to_ask(lessons.load(), "emperors"))["faults"]] == [2.0]
    assert "Is any person's head" in sent[0]["contents"][0]["parts"][1]["text"]
    assert g.confirm([{"at": 1, "claim": "a", "words": False}, {"at": 29.5, "claim": "b", "words": True}]) == [True, False]
    clips = [p["videoMetadata"] for p in sent[1]["contents"][0]["parts"] if "videoMetadata" in p]
    assert clips == [{"fps": 12, "startOffset": "0.00s", "endOffset": "4.00s"}, {"fps": 4, "startOffset": "18.00s", "endOffset": "30.00s"}]
