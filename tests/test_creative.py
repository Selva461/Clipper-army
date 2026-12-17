"""Hook engine, packaging, passage check, accounts."""
import csv
import json
import unittest
from pathlib import Path
import tempfile

from clipper import accounts, hooks, packaging, passages

M = {"streamer": "IShowSpeed", "type": "funny", "crowd_titles": ["speed meets hulk in gta 6", "funny clip"],
     "fame": {"clips": 37, "views": 52000}, "chat_said": [["LMAOOO", 40], ["NO WAY", 22]],
     "quote": "bro is that the actual hulk", "source_kind": "crowd_clips"}


class Hooks(unittest.TestCase):
    def test_options_are_factual_and_ranked(self):
        opts = hooks.options(M, use_llm=False)
        texts = [o["text"] for o in opts]
        self.assertFalse(any("people clipped it" in t for t in texts))  # no clip counts on screen (Avles 30 Nov)
        self.assertFalse(any("Funny clip" in t for t in texts))  # generic title dropped (<3 words... or generic)
        self.assertEqual(opts, sorted(opts, key=lambda o: -o["score"]))
        self.assertNotIn("bro is that", " ".join(texts))  # quote not lip-sync checked -> not used

    def test_fake_number_loses(self):
        f = hooks.facts(M)
        good, _ = hooks.score("Speed meets Hulk in GTA 6 (37 people clipped it)", f)
        fake, why = hooks.score("Speed meets Hulk in GTA 6 (500 people clipped it)", f)
        self.assertGreater(good, fake + 3)
        self.assertTrue(any("not in the facts" in w for w in why))

    def test_generic_loses_and_types(self):
        f = hooks.facts(M)
        self.assertLess(hooks.score("You won't believe this crazy moment", f)[0],
                        hooks.score("Speed meets Hulk in GTA 6", f)[0])
        self.assertEqual(hooks.htype("Why did Speed run?"), "question")
        self.assertEqual(hooks.htype("3 times Speed lost it"), "list")
        self.assertEqual(hooks.htype("Speed: Speed meets Hulk"), "label")

    def test_explore_every_5th(self):
        h, opts, pick = hooks.choose(M, 5, {"hook_llm": False})
        self.assertIn(pick, ("best", "experimental"))
        self.assertTrue(h)


class Packaging(unittest.TestCase):
    def test_title_and_cover_dont_repeat(self):
        opts = hooks.options(M, use_llm=False)
        pk = packaging.pick_pair(opts, M)
        self.assertLessEqual(len(pk["title"]), 60)
        self.assertEqual(pk["overlap"], [])
        self.assertTrue(pk["cover_text"])
        self.assertIn("speed", " ".join(pk["title"].lower().split()[:5]))

    def test_fit_title(self):
        t = packaging.fit_title("Speed meets the actual Hulk in GTA 6 and runs for his life across the map (37 people clipped it)",
                                "IShowSpeed", "Speed")
        self.assertLessEqual(len(t), 60)
        self.assertFalse(t.endswith(" "))

    def test_ig_caption_has_send_line(self):
        c, fam = packaging.ig_caption("Speed meets Hulk", M, "🎥 IShowSpeed\n\n#speed", alt="Speed vs the Hulk")
        self.assertTrue(c.startswith("Speed vs the Hulk"))  # caption line 1 != on-screen hook
        self.assertIn("Send this", c)


class Passages(unittest.TestCase):
    def test_hook_drop_gives_change(self):
        tmp = Path(tempfile.mkdtemp())
        rows = []
        for i in range(4):
            fo = tmp / f"c{i}"
            fo.mkdir()
            json.dump({"duration": 20}, open(fo / "youtube.qa.json", "w"))
            json.dump([{"words": [{"start": 0.5, "end": 1, "text": "yo"}]}], open(fo / "youtube.captions.json", "w"))
            json.dump({"hook": "h", "hook_options": [{"text": "h"}, {"text": "alt hook"}]}, open(fo / "post.json", "w"))
            rows.append({"platform": "youtube", "post_id": f"v{i}", "folder": str(fo)})
        def fetch(vid):  # v0 loses 40% in the first 2.5 s, the others 10%
            first = 0.6 if vid == "v0" else 0.9
            return [(x / 100, first if x <= 12 else first - (x - 12) / 400) for x in range(1, 101)]
        passages.CURVES = tmp / "curves.json"
        reps = passages.analyse(rows, fetch=fetch)
        self.assertEqual(len(reps), 4)
        self.assertTrue(reps[0]["decisions"][0].startswith("CHANGE"))
        self.assertIn("alt hook", reps[0]["decisions"][0])
        self.assertTrue(reps[1]["decisions"][0].startswith("KEEP"))


class Accounts(unittest.TestCase):
    def test_assign_one_account_per_platform_by_niche(self):
        tmp = Path(tempfile.mkdtemp())
        cfg = {"accounts": [{"id": "yt_a", "platform": "youtube", "streamers": ["ishowspeed"]},
                            {"id": "yt_b", "platform": "youtube", "streamers": ["kaicenat"]},
                            {"id": "ig_a", "platform": "instagram", "streamers": ["ishowspeed"]},
                            {"id": "ig_b", "platform": "instagram", "streamers": ["kaicenat"]}]}
        old = accounts.CONFIG_DIR
        accounts.CONFIG_DIR = tmp
        json.dump(cfg, open(tmp / "accounts.json", "w"))
        try:
            rows = []
            for i, who in enumerate(["IShowSpeed", "Kai Cenat", "IShowSpeed", "Kai Cenat"]):
                fo = tmp / f"clip{i}"
                fo.mkdir()
                json.dump({"streamer": who}, open(fo / "post.json", "w"))
                for plat in ("youtube", "instagram"):
                    rows.append({"folder": str(fo), "platform": plat, "video": f"{plat}.mp4", "qa_passed": "True",
                                 "status": "ready", "account": ""})
            with open(tmp / "queue.csv", "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0]))
                w.writeheader(); w.writerows(rows)
            accounts.assign(tmp)
            out = list(csv.DictReader(open(tmp / "queue.csv")))
            yt = {r["folder"][-1]: r["account"] for r in out if r["platform"] == "youtube"}
            self.assertEqual(yt, {"0": "yt_a", "1": "yt_b", "2": "yt_a", "3": "yt_b"})
            ig = {r["folder"][-1]: r["account"] for r in out if r["platform"] == "instagram"}
            self.assertEqual(ig, {"0": "ig_a", "1": "ig_b", "2": "ig_a", "3": "ig_b"})
            ok, _ = accounts.can_post(accounts.get("yt_a"))
            self.assertTrue(ok)
            for _ in range(3):
                accounts.record_post(accounts.get("yt_a"))
            ok, why = accounts.can_post(accounts.get("yt_a"))
            self.assertFalse(ok)
            for _ in range(3):
                accounts.record_post(accounts.get("yt_b"))  # 6 uploads = 300 thumbnail units since Jun 2026
            ok, why = accounts.can_post({**accounts.get("yt_b"), "max_per_day": 10})
            self.assertTrue(ok)  # was blocked at 9,900 units when an upload cost 1,600 (Avles 30 Nov log)
        finally:
            accounts.CONFIG_DIR = old


class Campaigns(unittest.TestCase):
    def test_brief_rules_and_bait(self):
        from clipper import campaigns, lint
        tmp = Path(tempfile.mkdtemp())
        json.dump({"campaigns": [{"name": "c1", "streamers": ["ishowspeed"], "formats": ["meme_box"],
                                  "guidelines": {"must_include": ["#ad"], "banned_words": ["leaked"]}}]},
                  open(tmp / "campaigns.json", "w"))
        old = campaigns.CONFIG_DIR
        campaigns.CONFIG_DIR = tmp
        try:
            self.assertEqual(campaigns.for_streamer("IShowSpeed")["name"], "c1")
            post = {"streamer": "IShowSpeed", "angle": "x",
                    "files": {"instagram": {"caption": "Speed leaked clip. Comment SPEED below", "qa_passed": True}}}
            e, _ = lint.check(post, "instagram")
            self.assertTrue(any("must include '#ad'" in x for x in e))
            self.assertTrue(any("banned word" in x for x in e))
            self.assertTrue(any("engagement bait" in x for x in e))
            json.dump({"campaigns": [{"name": "c2", "streamers": ["x"], "formats": ["a", "b", "c", "d"]}]},
                      open(tmp / "campaigns.json", "w"))
            with self.assertRaises(Exception):
                campaigns.load()
        finally:
            campaigns.CONFIG_DIR = old

    def test_no_pause_hook(self):  # Avles 30 Nov: same line on every clip, removed
        texts = [o["text"] for o in hooks.options(M, use_llm=False)]
        self.assertFalse(any(t.startswith("Pause the exact second") for t in texts))


class Lanes(unittest.TestCase):
    def test_sample_lanes_load_and_overlap_refused(self):
        import shutil
        tmp = Path(tempfile.mkdtemp())
        shutil.copy(Path(__file__).parent.parent / "config" / "accounts.example.json", tmp / "accounts.json")
        old = accounts.CONFIG_DIR
        accounts.CONFIG_DIR = tmp
        try:
            self.assertEqual(len([a for a in accounts.load() if a["platform"] == "instagram"]), 10)
            d = json.load(open(tmp / "accounts.json"))
            d["lanes"]["kai"]["streamers"].append("ishowspeed")
            json.dump(d, open(tmp / "accounts.json", "w"))
            with self.assertRaises(Exception):
                accounts.load()
        finally:
            accounts.CONFIG_DIR = old
