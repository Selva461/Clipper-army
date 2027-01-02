"""Moment Radar maths + chat parsers (SYNTHETIC chat, audio and clip data only)."""
import json
import unittest

import numpy as np

from clipper import radar
from clipper.platforms.kick import parse_kick_event
from clipper.platforms.twitch import parse_irc_line

LEX = {"laugh": {"kekw": 1.0, "lol": 0.5}, "hype": {"w": 0.5}, "sad": {"f": 0.6}, "shock": {"what": 0.5, "?": 0.6}}


def background(rng, dur=1800, rate=1.5, users=400):
    words = ["hi", "gg", "lol", "what", "nice", "chat is this real", "LETS GO", "who is that", "bro", "W", "KEKW"]
    return [{"t": t + rng.random(), "author": f"u{rng.integers(0, users)}", "text": str(rng.choice(words))}
            for t in range(dur) for _ in range(rng.poisson(rate))]


def laugh_wall(rng, t0, t1, rate=10):
    return [{"t": t + rng.random(), "author": f"v{rng.integers(0, 5000)}",
             "text": str(rng.choice(["KEKW", "KEKW KEKW", "LMAOOO", "💀💀", "OMEGALUL", "HE REALLY SAID THAT"]))}
            for t in range(t0, t1) for _ in range(rng.poisson(rate))]


def quiet_audio(dur=1800, loud=None, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(0, dur, 0.5)
    db = -30 + rng.normal(0, 2, len(t))
    if loud:
        db[(t >= loud[0]) & (t < loud[1])] = -8.0
    return t, db


class Radar(unittest.TestCase):
    def test_laugh_wall_is_funny_and_pinned_to_the_audio(self):
        rng = np.random.default_rng(0)
        msgs = background(rng) + laugh_wall(rng, 905, 920)
        res = radar.scan_signals(1800, msgs=msgs, loud=quiet_audio(loud=(896, 899)))
        self.assertEqual(len(res["moments"]), 1, [radar.describe(m) for m in res["moments"]])
        m = res["moments"][0]
        self.assertEqual(m["type"], "funny")
        self.assertEqual(m["anchor"], "loudness_before_chat")
        self.assertTrue(890 <= m["t"] <= 900, m)  # chat peaked ~10 s later; the moment is the audio
        self.assertIn("kekw", [s for s, _ in m["chat_said"]])

    def test_chat_only_spike_is_backdated(self):
        rng = np.random.default_rng(1)
        res = radar.scan_signals(1800, msgs=background(rng) + laugh_wall(rng, 905, 920))
        m = res["moments"][0]
        self.assertEqual(m["anchor"], "chat_lag_estimate")
        self.assertLess(m["t"], m["spike_t"])

    def test_two_account_spam_is_not_a_moment(self):
        rng = np.random.default_rng(2)
        spam = [{"t": t + rng.random(), "author": str(rng.choice(["bot1", "bot2"])), "text": "buy followers"}
                for t in range(1400, 1410) for _ in range(12)]
        res = radar.scan_signals(1800, msgs=background(rng) + spam)
        self.assertFalse(any(1380 <= m["spike_t"] <= 1420 for m in res["moments"]), res["moments"])

    def test_emote_mix_is_relative_to_this_chat(self):
        rng = np.random.default_rng(3)  # a chat that ALWAYS laughs at the same rate has no funny moment
        msgs = [{"t": t + rng.random(), "author": f"u{rng.integers(0, 3000)}", "text": "KEKW"}
                for t in range(1800) for _ in range(rng.poisson(3))]
        self.assertEqual(radar.scan_signals(1800, msgs=msgs)["moments"], [])

    def test_viewer_jump_counts_but_not_after_a_raid(self):
        samples = [(t, 10000) for t in range(0, 600, 60)] + [(600, 13000), (660, 13100)]
        v = radar.viewers_signal(samples, 700)
        self.assertEqual(v.v.max(), 5.0)
        self.assertEqual(radar.viewers_signal(samples, 700, raids=[590]).v.max(), 0.0)

    def test_clips_cluster_into_one_crowd_moment(self):
        clips = [{"offset": 100, "duration": 30, "views": 20000, "title": "HE DID WHAT", "url": "a", "video_id": "v"},
                 {"offset": 110, "duration": 25, "views": 3000, "title": "no way", "url": "b", "video_id": "v"},
                 {"offset": 900, "duration": 30, "views": 50, "title": "later", "url": "c", "video_id": "v"},
                 {"offset": None, "duration": 20, "views": 70000, "title": "vod deleted", "url": "d"}]
        cl = radar.cluster_clips(clips)
        self.assertEqual(cl[0]["urls"], ["d"])  # most views first, even without a VOD
        main = next(c for c in cl if "a" in c["urls"])
        self.assertEqual((main["n_clips"], main["views"], main["titles"][0]), (2, 23000, "HE DID WHAT"))
        self.assertTrue(100 < main["t"] < 135)
        self.assertGreater(radar.fame_score(23000, 2), radar.fame_score(50, 1))

    def test_clip_votes_drive_the_score(self):
        clips = [{"offset": 600, "duration": 30, "views": 5000} for _ in range(4)]
        res = radar.scan_signals(1800, loud=quiet_audio(), clips=clips)
        self.assertTrue(600 <= res["moments"][0]["spike_t"] <= 630)
        self.assertIn("clips", res["moments"][0]["fame"])

    def test_heatmap_peaks_skip_the_opening(self):
        hm = [{"start_time": i * 36.0, "end_time": (i + 1) * 36.0, "value": v}
              for i, v in enumerate([1.0, 0.9] + [0.2] * 47 + [0.95] + [0.2] * 50)]
        pk = radar.heatmap_peaks(hm)
        self.assertEqual(len(pk), 1)
        self.assertAlmostEqual(pk[0]["start"], 49 * 36.0)

    def test_live_window_offset(self):
        rng = np.random.default_rng(4)
        msgs = [{**m, "t": m["t"] + 10000} for m in background(rng, 600) + laugh_wall(rng, 305, 320)]
        t, db = quiet_audio(600, loud=(297, 299))
        res = radar.scan_signals(10600, t_offset=10000, msgs=msgs, loud=(t + 10000, db))
        self.assertTrue(10290 <= res["moments"][0]["t"] <= 10300, res["moments"][0])

    def test_message_emotions_whole_words(self):
        self.assertEqual(radar.message_emotions("whatever bro", LEX), {})
        self.assertEqual(radar.message_emotions("W W W", LEX), {"hype": 0.5})
        self.assertEqual(radar.message_emotions("so fun", LEX), {})
        self.assertEqual(radar.message_emotions("F", LEX), {"sad": 0.6})
        self.assertEqual(radar.message_emotions("[emote:37226:KEKW]", LEX), {"laugh": 1.0})
        self.assertEqual(radar.message_emotions("hahahaha", LEX)["laugh"], 0.6)
        self.assertEqual(radar.message_emotions("???", LEX), {"shock": 0.6})
        self.assertEqual(radar.norm_msg("LMAOOOO LMAOOOO"), "lmaoo")


class ChatParsers(unittest.TestCase):
    def test_twitch_irc(self):
        msg = parse_irc_line("@badges=;display-name=SomeViewer;emotes= :someviewer!someviewer@someviewer.tmi.twitch.tv "
                             "PRIVMSG #kaicenat :KEKW KEKW")
        self.assertEqual(msg, {"kind": "msg", "text": "KEKW KEKW", "author": "someviewer"})
        raid = parse_irc_line("@display-name=R;msg-id=raid;msg-param-login=r;msg-param-viewerCount=1500 "
                              ":tmi.twitch.tv USERNOTICE #kaicenat")
        self.assertEqual((raid["kind"], raid["viewers"]), ("raid", 1500))
        self.assertIsNone(parse_irc_line(":tmi.twitch.tv 001 justinfan1 :Welcome"))

    def test_kick_pusher(self):
        ev = {"event": "App\\Events\\ChatMessageEvent",
              "data": json.dumps({"content": "[emote:37226:KEKW] bro", "sender": {"username": "Viewer1"}})}
        self.assertEqual(parse_kick_event(ev), {"kind": "msg", "text": "KEKW bro", "author": "viewer1"})
        self.assertIsNone(parse_kick_event({"event": "pusher:pong", "data": {}}))


if __name__ == "__main__":
    unittest.main()
