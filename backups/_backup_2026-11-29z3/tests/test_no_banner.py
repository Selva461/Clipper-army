"""The red angle banner: off for new clips via "angle": false; `no-banner` strips it from waiting clips only."""
import csv
import json

from clipper import lint, render, unbanner


def make(root, folder, status, plat="youtube"):
    d = root / "posts" / "2026-11-29" / folder
    d.mkdir(parents=True)
    (d / "clip_source.mp4").write_bytes(b"src")
    (d / f"{plat}.mp4").write_bytes(b"old")
    (d / f"edl_{plat}.json").write_text(json.dumps({"source": {"file": "clip_source.mp4"},
                                                   "angle_text": "One of the most-clipped Speed moments ever (2026)"}))
    (d / "post.json").write_text(json.dumps({"angle": "One of the most-clipped Speed moments ever (2026)"}))
    return {"folder": str(d), "platform": plat, "video": f"{plat}.mp4", "qa_passed": "True", "status": status, "posted_url": ""}


def test_strips_only_waiting_clips(tmp_path, monkeypatch):
    monkeypatch.setattr(unbanner, "ROOT", tmp_path)
    rows = [make(tmp_path, "01_a", ""), make(tmp_path, "02_b", "published"), make(tmp_path, "03_c", "scheduled")]
    with open(tmp_path / "posts" / "2026-11-29" / "queue.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    seen = []

    def fake_render(edl, src, out, platform):
        seen.append(edl)
        out.write_bytes(b"new")
        return {"passed": True}
    monkeypatch.setattr(render, "render", fake_render)
    jobs = unbanner.todo()
    assert [ep.parent.name for ep, _ in jobs] == ["01_a"]
    print(unbanner.strip(*jobs[0]))
    d = jobs[0][0].parent
    assert seen[0]["angle_text"] is None and seen[0]["angle"] is False
    assert (d / "youtube.mp4").read_bytes() == b"new" and (d / "youtube.mp4.bak").read_bytes() == b"old"
    post = json.loads((d / "post.json").read_text())
    assert "angle" not in post and post["angle_off"] is True
    assert unbanner.todo() == []  # done once


def test_lint_quiet_when_banner_off():
    _, warns = lint.check({"angle_off": True, "files": {}}, "youtube")
    assert not any("angle" in w for w in warns)
