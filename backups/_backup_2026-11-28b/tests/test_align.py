"""Aligner checks on SYNTHETIC audio (tests/synth.py) with a known edit: we build a 'viral clip'
from known pieces of a fake 'stream', then check the aligner recovers every cut, insert,
replay and speed change. No real stream audio is used or claimed."""
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from clipper.align import align_audio
from clipper.media import decode_audio
from tests.synth import SR, sweep, synth_source


def wav(path, audio):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", str(path)],
                   input=audio.astype(np.float32).tobytes(), check=True)


class AlignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = synth_source(90)
        s = lambda a, b: cls.src[int(a * SR):int(b * SR)]
        # known edit: keep 10-14, cut to 20-26, insert 0.8 s sweep (SFX), keep 30-34, replay 12-13
        cls.clip = np.concatenate([s(10, 14), s(20, 26), sweep(0.8), s(30, 34), s(12, 13)])

    def check_edit(self, res, speed=1.0, off=0.0, tol=0.15):
        segs = res["segments"]
        self.assertEqual(len(segs), 4, segs)
        exp_src = [(10, 14), (20, 26), (30, 34), (12, 13)]
        for seg, (a, b) in zip(segs, exp_src):
            self.assertAlmostEqual(seg["src_in"], a + off, delta=tol)
            self.assertAlmostEqual(seg["src_out"], b + off, delta=tol)
        types = [e["type"] for e in res["events"]]
        self.assertEqual(types, ["cut", "cut", "replay"])
        self.assertAlmostEqual(res["events"][0]["removed_s"], 6.0, delta=tol)
        self.assertEqual(len(res["unmatched"]), 1)  # the inserted sweep
        u = res["unmatched"][0]
        self.assertAlmostEqual(u["clip_in"], 10.0 / speed, delta=tol)
        self.assertAlmostEqual(u["clip_out"], 10.8 / speed, delta=tol)

    def test_clean(self):
        self.check_edit(align_audio(self.clip, self.src, speeds=None))

    def test_background_music(self):
        music = synth_source(len(self.clip) / SR, seed=5) * 0.3
        self.check_edit(align_audio(self.clip + music, self.src, speeds=None))

    def test_speedup_and_lossy_reencode(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            wav(d / "clip.wav", self.clip)
            wav(d / "src.wav", self.src)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", d / "clip.wav", "-af", "atempo=1.2", "-ac", "2",
                            "-ar", "44100", "-c:a", "aac", "-b:a", "64k", d / "clip.m4a"], check=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", d / "src.wav", "-ac", "2", "-ar", "48000",
                            "-c:a", "aac", "-b:a", "96k", d / "src.m4a"], check=True)
            res = align_audio(decode_audio(d / "clip.m4a"), decode_audio(d / "src.m4a"), ref_offset=12458.0)
        self.assertEqual(res["speed"], 1.2)
        self.check_edit(res, speed=1.2, off=12458.0)


if __name__ == "__main__":
    unittest.main()
