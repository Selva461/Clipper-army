"""Part 2 checks.

The API tests use MOCKED responses shaped like the YouTube Data API v3 / Twitch Helix docs
(field names only). IDs, titles, comments and numbers are synthetic placeholders, so these tests
prove the parsing + ranking logic, not that any real VOD exists. The real lookup needs your keys.
"""
import os
import unittest
from unittest import mock

from clipper import stream_finder as sf
from clipper import platforms
from clipper.platforms import twitch as tw_mod, youtube as yt_mod


def fake_youtube(method, url, params=None, headers=None, json_body=None, timeout=60, retries=4):
    if url.endswith("/channels"):
        return {"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UU_SYNTH"}}}]}
    if url.endswith("/playlistItems"):
        return {"items": [{"contentDetails": {"videoId": "SYNTHVID001", "videoPublishedAt": "2026-11-19T10:00:00Z"}},
                          {"contentDetails": {"videoId": "SYNTHVID002", "videoPublishedAt": "2026-11-18T10:00:00Z"}}]}
    if url.endswith("/videos"):
        return {"items": [
            {"id": "SYNTHVID001", "snippet": {"title": "synthetic part 2"}, "contentDetails": {"duration": "PT23H41M23S"},
             "liveStreamingDetails": {"actualStartTime": "2026-11-19T13:00:00Z", "actualEndTime": "2026-11-20T12:41:23Z"}},
            {"id": "SYNTHVID002", "snippet": {"title": "synthetic part 1"}, "contentDetails": {"duration": "PT10H"},
             "liveStreamingDetails": {"actualStartTime": "2026-11-18T13:00:00Z", "actualEndTime": "2026-11-18T23:00:00Z"}}]}
    if url.endswith("/commentThreads"):
        if params.get("videoId") != "SYNTHVID001":
            return {"items": []}
        c = lambda text, likes: {"snippet": {"topLevelComment": {"snippet": {"textDisplay": text, "likeCount": likes}}}}
        return {"items": [c("3:28:08 the 98% save", 900), c("3:28:10 he deleted the save", 300),
                          c("3:28:40 deletion arc", 50), c("1:02:03 unrelated moment", 2000)]}
    raise AssertionError(url)


def fake_twitch(method, url, params=None, headers=None, json_body=None, timeout=60, retries=4):
    if "oauth2/token" in url:
        return {"access_token": "synthetic"}
    if url.endswith("/users"):
        return {"data": [{"id": "111"}]}
    if url.endswith("/search/categories"):
        return {"data": [{"id": "498566", "name": "Slots & Casino"}, {"id": "1", "name": "Casino Royale Game"}]}
    if url.endswith("/videos"):
        return {"data": [{"id": "999", "title": "synthetic vod", "url": "https://www.twitch.tv/videos/999",
                          "created_at": "2026-11-19T13:00:00Z", "duration": "23h41m23s"}], "pagination": {}}
    if url.endswith("/clips"):
        return {"data": [
            {"url": "https://clips.twitch.tv/a", "title": "chat he's driving", "video_id": "999", "vod_offset": 100, "view_count": 9000},
            {"url": "https://clips.twitch.tv/b", "title": "98% SAVE DELETED", "video_id": "999", "vod_offset": 12487, "view_count": 500},
        ], "pagination": {}}
    raise AssertionError(url)


class StreamFinderTests(unittest.TestCase):
    def test_streamer_inference(self):
        self.assertEqual(sf.resolve_streamer("IShowSpeed 98% save deletion", "some_clip_page")[0], "ishowspeed")
        self.assertEqual(sf.resolve_streamer("lost it all #ishowspeed", "clips")[0], "ishowspeed")
        self.assertIsNone(sf.resolve_streamer("gta 6 speedrun record", "x")[0])  # 'speed' is whole-word only

    def test_keywords_and_window(self):
        self.assertEqual(sf.caption_keywords("IShowSpeed 98% save deletion", drop={"ishowspeed", "speed"}),
                         ["98%", "save", "deletion"])
        w = sf.make_window(12488, 30, 30)
        self.assertEqual((w["start"], w["end"]), ("03:27:38.0", "03:28:38.0"))

    def test_known_timestamp_offline(self):
        with mock.patch.dict(os.environ, {"YOUTUBE_API_KEY": "", "TWITCH_CLIENT_ID": "", "TWITCH_CLIENT_SECRET": ""}):
            r = sf.find_stream("IShowSpeed 98% save deletion", "ishowspeed", timestamp="03:28:08")
        self.assertEqual(r["timestamp"], "03:28:08.0")
        self.assertEqual(r["window"]["start_sec"], 12458.0)
        self.assertIsNone(r["stream_url"])  # never invented: needs an API lookup or --vod-url

    def test_vod_url_gives_link_and_download_cmd(self):
        r = sf.find_stream("IShowSpeed 98% save deletion", "x", timestamp="03:28:08",
                           vod_url="https://youtu.be/SYNTHVID001")
        self.assertEqual(r["url_at_timestamp"], "https://www.youtube.com/watch?v=SYNTHVID001&t=12488s")
        self.assertIn('--download-sections "*03:27:38-03:28:38"', r["download_cmd"])

    def test_youtube_comments_flow(self):
        platforms.reset_stream_sources()
        with mock.patch.dict(os.environ, {"YOUTUBE_API_KEY": "synthetic", "TWITCH_CLIENT_ID": ""}), \
                mock.patch.object(yt_mod, "http_json", side_effect=fake_youtube):
            r = sf.find_stream("IShowSpeed 98% save deletion", "some_clip_page", posted_at="2026-11-20T15:00:00Z",
                               platform="youtube")
        platforms.reset_stream_sources()
        self.assertEqual(r["vod_id"], "SYNTHVID001")
        self.assertEqual(r["method"], "youtube_comments")
        self.assertEqual(r["timestamp"], "03:28:08.0")  # like-weighted median of the matching cluster
        self.assertEqual(r["window"]["end"], "03:28:38.0")
        self.assertEqual(len(r["candidates"]), 2)

    def test_kick_links_and_vod_url(self):
        links = sf.links_in_caption("og: https://kick.com/xqc/videos/37af8853-e784-4a57-a51f-6cefe328903e")
        self.assertEqual(links[0]["platform"], "kick")
        v = sf.vod_from_link(links[0])
        self.assertEqual(v.url, "https://kick.com/xqc/videos/37af8853-e784-4a57-a51f-6cefe328903e")
        self.assertEqual(v.url_at(100), v.url)  # Kick has no documented start-time parameter

    def test_twitch_clip_flow(self):
        platforms.reset_stream_sources()
        with mock.patch.dict(os.environ, {"TWITCH_CLIENT_ID": "s", "TWITCH_CLIENT_SECRET": "s", "YOUTUBE_API_KEY": ""}), \
                mock.patch.object(tw_mod, "http_json", side_effect=fake_twitch):
            r = sf.find_stream("IShowSpeed 98% save deletion", "x", posted_at="2026-11-20T15:00:00Z", platform="twitch")
        platforms.reset_stream_sources()
        self.assertEqual(r["method"], "twitch_clip")
        self.assertEqual(r["timestamp_sec"], 12487.0)  # keyword-matching clip beats the more-viewed unrelated one
        self.assertEqual(r["url_at_timestamp"], "https://www.twitch.tv/videos/999?t=3h28m07s")


if __name__ == "__main__":
    unittest.main()
