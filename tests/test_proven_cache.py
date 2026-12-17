from clipper import proven


class Api:
    n = 0

    def search_short_ids(self, q, limit, since):
        Api.n += 1
        return []

    def videos(self, ids):
        return []


def test_one_search_per_streamer_per_day(tmp_path, monkeypatch):
    monkeypatch.setattr(proven, "CACHE", tmp_path / "vodprints")
    proven.top_shorts(Api(), "kai cenat", 30, 12, 10, set())
    proven.top_shorts(Api(), "kai cenat", 30, 12, 10, set())
    assert Api.n == 1
