"""Render -> Edit DNA round trip on SYNTHETIC media (ffmpeg test pattern + generated noise audio).

We render a 'human edit' with known cuts and framing, then check that the DNA extractor
recovers it, and that the cutter + renderer + QA gate produce a valid vertical clip.
"""
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from clipper.cutter import plan_cut
from clipper.edit_dna import extract
from clipper.render import render

OFF = 1000.0


def make_source(path: Path) -> None:
    sr, dur = 48000, 40
    rng = np.random.default_rng(3)
    a = np.zeros(sr * dur, np.float32)

    def put(t0, t1, amp):
        a[int(t0 * sr):int(t1 * sr)] += (rng.standard_normal(int((t1 - t0) * sr)) * amp).astype(np.float32)

    put(0, 8, 0.05)          # 'speech'
    put(10.5, 20, 0.05)      # 2.5 s of dead air before this
    put(23, 25.5, 0.5)       # loud reaction
    put(25.5, 40, 0.004)
    raw = path.with_suffix(".f32")
    a.tofile(raw)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size=1920x1080:rate=30:duration={dur}",
                    "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", str(raw), "-c:v", "libx264", "-preset", "veryfast",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path)], check=True)


class MediaPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.src = cls.tmp / "source.mp4"
        make_source(cls.src)

    def test_cutter_measures_and_renders(self):
        m = {"beats": [{"t": OFF + 5, "role": "stakes"}, {"t": OFF + 21, "role": "payoff"},
                       {"t": OFF + 23, "role": "reaction"}], "streamer": "Synthetic"}
        edl, rep = plan_cut(m, source=self.src, file_offset=OFF)
        self.assertTrue(any("dead-air" in r and "2 dead-air span" in r for r in rep), rep)
        self.assertAlmostEqual(edl["segments"][0]["src_in"], OFF + 4.0)
        self.assertLess(edl["segments"][-1]["src_out"] - (OFF + 23), 4.01)  # ends on the reaction
        edl["captions"] = {"mode": "none"}
        edl["hook_text"] = "SYNTHETIC hook line"
        for plat in ("youtube", "instagram"):
            qa = render(edl, self.src, self.tmp / f"cut_{plat}.mp4", platform=plat)
            self.assertTrue(qa["passed"], qa)
            stakes = next(c for c in qa["checks"] if c["check"].startswith("stakes"))
            self.assertTrue(stakes["ok"])

    def test_dna_recovers_a_known_human_edit(self):
        human = {"schema": "edl/1", "platform": "youtube", "source": {"file_offset_sec": OFF},
                 "facecam": {"x": 0.7, "y": 0.05, "w": 0.28, "h": 0.3},
                 "segments": [{"src_in": OFF + 4, "src_out": OFF + 8, "layout": "fit"},
                              {"src_in": OFF + 12, "src_out": OFF + 16, "layout": "fill", "zoom": 2.0, "cx": .5, "cy": .5},
                              {"src_in": OFF + 20, "src_out": OFF + 24, "layout": "split"}],
                 "captions": {"mode": "none"}}
        clip = self.tmp / "human.mp4"
        render(human, self.src, clip)
        dna = extract(clip, self.src, OFF, out_dir=self.tmp / "dna")
        m = dna["measured"]
        self.assertEqual(len(m["kept"]), 3)
        self.assertEqual([round(c["removed_s"]) for c in m["cuts"]], [4, 4])
        layouts = {}
        for c in m["crop_samples"]:
            if c.get("ok"):
                layouts.setdefault(int(c["t"] // 4), []).append(c["layout"])
        self.assertEqual(max(set(layouts[0]), key=layouts[0].count), "fit")
        self.assertEqual(max(set(layouts[1]), key=layouts[1].count), "fill")
        self.assertEqual(max(set(layouts[2]), key=layouts[2].count), "split")
        zooms = [c["zoom"] for c in m["crop_samples"] if c.get("ok") and c["layout"] == "fill"]
        self.assertAlmostEqual(float(np.median(zooms)), 2.0, delta=0.45)
        self.assertTrue((self.tmp / "dna" / "human_edit.edl.json").exists())
        self.assertTrue((self.tmp / "dna" / "prompt.md").exists())


if __name__ == "__main__":
    unittest.main()
