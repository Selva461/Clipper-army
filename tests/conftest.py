"""Every test gets its own empty fingerprint / layout / meme stores (they live in data/ in real runs)."""
import pytest


@pytest.fixture(autouse=True)
def _isolated_stores(tmp_path, monkeypatch):
    from clipper import accounts, fingerprint, layouts, memes, publish_youtube, vhash
    monkeypatch.setattr(fingerprint, "STORE", tmp_path / "fingerprints.json")
    monkeypatch.setattr(layouts, "STORE", tmp_path / "facecam_layouts.json")
    monkeypatch.setattr(memes, "STATE", tmp_path / "meme_state.json")
    monkeypatch.setattr(vhash, "STORE", tmp_path / "vhashes.json")
    monkeypatch.setattr(accounts, "QUOTA", tmp_path / "quota.json")
    monkeypatch.setattr(publish_youtube, "PAUSE", tmp_path / "youtube_pause.json")
