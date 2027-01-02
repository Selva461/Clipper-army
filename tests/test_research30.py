"""30 Nov research batch: cheap pre-download checks, name-first titles, Instagram caption shape,
Groq-then-Gemini with cache + daily token budget, chat notices ignored, AI gate, originality warning."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from clipper import app, daily, llm, packaging, radar
from clipper.cutter import post_metadata

M = {"streamer": "IShowSpeed", "type": "funny"}


class Precheck(unittest.TestCase):
    def test_drops_made_slur_gambling(self):
        ms = [{"vod_id": "v1", "timestamp": "00:10:00", "crowd_titles": ["speed runs"]},
              {"vod_id": "v1", "timestamp": "01:00:40", "crowd_titles": ["near the one already made"]},
              {"vod_id": "v2", "timestamp": "00:05:00", "crowd_titles": ["huge slots win"]}]
        notes = []
        out = daily.precheck(ms, {"moments_done": ["v1@120"]}, notes)
        self.assertEqual([m["timestamp"] for m in out], ["00:10:00"])
        self.assertIn("made", notes[0])
        self.assertIn("gambling", notes[0])


class Titles(unittest.TestCase):
    def test_name_goes_first(self):
        self.assertTrue(packaging.fit_title("The Hulk chased Speed across GTA 6", "IShowSpeed", "Speed").startswith("Speed: "))
        self.assertEqual(packaging.fit_title("Speed meets the Hulk", "IShowSpeed", "Speed"), "Speed meets the Hulk")

    def test_youtube_title_name_first(self):
        t = post_metadata("The Hulk chased Speed", "IShowSpeed", "youtube", [], "youtube")["title"]
        self.assertTrue(t.startswith("IShowSpeed: "))


class IgCaption(unittest.TestCase):
    def test_shape(self):
        tags = "🎥 IShowSpeed on Youtube\n\n#a #b #c #d #e #f #g"
        long_alt = "The actual Hulk chased him across the whole map while chat begged him to stop running away"
        for idx in range(4):
            c, fam = packaging.ig_caption("Speed meets Hulk", M, tags, alt=long_alt, idx=idx)
            first = c.split("\n")[0]
            self.assertTrue(first.startswith("Speed: "))
            self.assertLess(len(first), 80)
            self.assertNotIn("No context needed", c)
            self.assertIn("Send this", c)
            self.assertEqual(c.count("#"), 5)
            self.assertNotEqual(fam, "chaos")


class Providers(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.p = [mock.patch.object(llm, "CACHE_DIR", d / "cache"), mock.patch.object(llm, "USAGE", d / "use.json"),
                  mock.patch.dict("os.environ", {"GROQ_API_KEY": "x", "GEMINI_API_KEY": "y", "CLIPPER_AI": ""}),
                  mock.patch.object(llm, "_ollama_up", return_value=False)]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()

    def test_gemini_first_groq_backup(self):
        self.assertEqual(llm.providers()[:2], ["gemini", "groq"])
        seen = []

        def call(p, *a):
            seen.append(p)
            if p == "gemini":
                raise llm.ClipperError("503 high demand")
            return "ok"
        with mock.patch.object(llm, "_call", side_effect=call):
            self.assertEqual(llm.ask("s", "q1"), "ok")
        self.assertEqual(seen, ["gemini", "groq"])

    def test_cache_and_budget(self):
        with mock.patch.object(llm, "_call", return_value="answer") as c:
            llm.ask("s", "same question")
            llm.ask("s", "same question")
            self.assertEqual(c.call_count, 1)  # 2nd = saved answer
        self.assertGreater(llm.used_today("gemini"), 0)

        def busy(p, *a):
            if p == "gemini":
                raise llm.ClipperError("503")
            return "g"
        with mock.patch.object(llm, "used_today", return_value=189_999), \
             mock.patch.object(llm, "_call", side_effect=busy) as c, mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": ""}):
            with self.assertRaises(llm.ClipperError) as e:
                llm.ask("s", "new question")  # Gemini busy, Groq's free day used up
            self.assertIn("daily free tokens", str(e.exception))
            self.assertEqual([x[0][0] for x in c.call_args_list], ["gemini"])


class ChatNotices(unittest.TestCase):
    def test_sub_train_not_a_spike(self):
        msgs = [{"t": 100 + i * 0.1, "author": f"u{i}", "text": f"u{i} gifted 5 subs to the community"} for i in range(40)]
        sig = radar.chat_signals(msgs, 300)
        self.assertEqual(float(sig["_count"].v.sum()), 0.0)


class Gate(unittest.TestCase):
    def test_drop_and_rank(self):
        ms = [{"streamer": s} for s in "ABCD"]
        notes = []
        with mock.patch("clipper.llm.available", return_value=True), \
             mock.patch("clipper.llm.ask", return_value='{"rank": [2, 0, 3], "drop": {"1": "needs context"}}'):
            out = daily.ai_gate(ms, notes)
        self.assertEqual([m["streamer"] for m in out], ["C", "A", "D"])
        self.assertIn("needs context", notes[0])

    def test_bad_answer_keeps_list(self):
        ms = [{"streamer": s} for s in "ABC"]
        with mock.patch("clipper.llm.available", return_value=True), mock.patch("clipper.llm.ask", return_value="nope"):
            self.assertEqual(daily.ai_gate(ms, []), ms)


class Originality(unittest.TestCase):
    def test_warns_without_voice_or_edit(self):
        d = Path(tempfile.mkdtemp())
        (d / "edl_youtube.json").write_text(json.dumps({"segments": [{"layout": "fit"}]}))
        self.assertIn("Originality", app.originality(d, "youtube", {"hook": "h"}))
        self.assertIsNone(app.originality(d, "youtube", {"hook": "h", "voice_take": "x"}))
        (d / "edl_youtube.json").write_text(json.dumps({"segments": [{"layout": "fit"}, {"zoom": 1.4}]}))
        self.assertIsNone(app.originality(d, "youtube", {"hook": "h"}))


class PostHour(unittest.TestCase):
    def test_hour_feature(self):
        from clipper import lessons
        fs = lessons._features({"folder": "/nonexistent", "platform": "youtube", "posted_at": "2026-12-01T05:00"})
        self.assertIn("posted 05:00 your time", fs)


if __name__ == "__main__":
    unittest.main()


class UseCut(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.p = mock.patch.object(app, "POSTS", self.root)
        self.p.start()
        d = self.root / "2026-12-01" / "c1"
        d.mkdir(parents=True)
        (d.parent / "queue.csv").write_text("folder,platform,status,video\n"
                                            f"{d},youtube,ready,youtube.mp4\n{d},instagram,ready,instagram.mp4\n")
        (d / "youtube.mp4").write_bytes(b"YT")
        (d / "instagram.mp4").write_bytes(b"IG")
        (d / "youtube.qa.json").write_text('{"duration": 40}')
        (d / "instagram.qa.json").write_text('{"duration": 25}')
        (d / "post.json").write_text("{}")
        self.d = d

    def tearDown(self):
        self.p.stop()

    def test_both_ways_and_back(self):
        d = self.d
        self.assertIn("both", app.use_cut("2026-12-01", "c1", "instagram"))
        self.assertEqual((d / "youtube.mp4").read_bytes(), b"IG")
        self.assertEqual((d / "youtube_own.mp4").read_bytes(), b"YT")
        self.assertIn("both", app.use_cut("2026-12-01", "c1", "youtube"))  # switch straight over
        self.assertEqual((d / "instagram.mp4").read_bytes(), b"YT")
        self.assertEqual((d / "youtube.mp4").read_bytes(), b"YT")
        app.use_cut("2026-12-01", "c1", "own")
        self.assertEqual((d / "youtube.mp4").read_bytes(), b"YT")
        self.assertEqual((d / "instagram.mp4").read_bytes(), b"IG")
        self.assertEqual(json.loads((d / "post.json").read_text()), {})

    def test_youtube_cap_and_voice(self):
        (self.d / "instagram.qa.json").write_text('{"duration": 75}')
        self.assertIn("59", app.use_cut("2026-12-01", "c1", "instagram"))
        (self.d / "post.json").write_text('{"voice_take": true}')
        self.assertIn("Remove your take", app.use_cut("2026-12-01", "c1", "youtube"))


class PlatLen(unittest.TestCase):
    def test_lengths(self):
        cfg = json.loads((Path(daily.__file__).parent.parent / "config" / "daily.json").read_text())
        self.assertEqual(daily.plat_len(cfg, "instagram", {"type": "hype"}), (20.0, 30.0))
        self.assertEqual(daily.plat_len(cfg, "instagram", {"type": "funny"}), (12.0, 18.0))
        self.assertEqual(daily.plat_len(cfg, "youtube", {"type": "funny"}), (18.0, 45.0))
        self.assertEqual(daily.plat_len(cfg, "youtube", {"beats": [1]})[1], 90.0)

    def test_cap_keeps_cold_open_flash(self):
        from clipper import lengthcap
        edl = {"segments": [{"src_in": 50, "src_out": 51, "replay": True, "flash": True},
                            {"src_in": 10, "src_out": 60}, {"src_in": 55, "src_out": 58, "replay": True}],
               "beats": [{"role": "stakes", "t": 30}, {"role": "reaction", "t": 55}]}
        lengthcap.cap(edl, 30)
        self.assertTrue(edl["segments"][0].get("flash"))
        self.assertEqual(len(edl["segments"]), 2)
        self.assertGreaterEqual(edl["segments"][1]["src_in"], 29.7)


class Spread(unittest.TestCase):
    def test_spread(self):
        from clipper import ahead
        self.assertEqual(ahead.spread(list(range(10)))[:3], [0, 9, 4])
        self.assertEqual(sorted(ahead.spread(list(range(10)))), list(range(10)))


class Speed(unittest.TestCase):
    def test_whisper_picks_gpu_when_there_is_one(self):
        from clipper import captions
        fake = mock.MagicMock()
        fake.get_cuda_device_count.return_value = 1
        with mock.patch.dict("sys.modules", {"ctranslate2": fake}), mock.patch.dict("os.environ", {"WHISPER_DEVICE": "", "WHISPER_COMPUTE": ""}):
            self.assertEqual(captions.whisper_opts(), {"device": "cuda", "compute_type": "int8_float16"})
            fake.get_cuda_device_count.return_value = 0
            self.assertEqual(captions.whisper_opts(), {"device": "cpu", "compute_type": "int8"})
        with mock.patch.dict("os.environ", {"WHISPER_DEVICE": "cpu", "WHISPER_COMPUTE": ""}):
            self.assertEqual(captions.whisper_opts()["device"], "cpu")

    def test_gpu_without_cuda_libs_falls_back_to_cpu(self):
        from clipper import captions
        gpu = mock.MagicMock()
        gpu.transcribe.side_effect = RuntimeError("Library cublas64_12.dll is not found or cannot be loaded")
        cpu = mock.MagicMock()
        cpu.transcribe.return_value = (iter([]), None)
        fw = mock.MagicMock()
        fw.WhisperModel.return_value = cpu
        with mock.patch.object(captions, "_MODEL", gpu), mock.patch.dict("sys.modules", {"faster_whisper": fw}), \
             mock.patch("clipper.media.decode_audio", return_value=[0.0] * 160):
            out = captions.transcribe(Path(tempfile.mkdtemp()) / "x.mp4", cache=False)
            self.assertIs(captions._MODEL, cpu)
        self.assertEqual(out.get("words"), [])
        self.assertEqual(fw.WhisperModel.call_args[1], {"device": "cpu", "compute_type": "int8"})

    def test_keep_awake_is_safe_everywhere(self):
        from clipper.common import keep_awake
        with keep_awake():
            pass
