"""Draws the channel's still pictures with the same cast as the Reels: python art.py -> build/art/profile.jpg and banner.jpg."""
import reel
from reel import render

SIZES = {"profile": (1080, 1080), "banner": (2560, 1440)}


def picture(name):
    render.W, render.H = SIZES[name]
    got = {}
    render.draw(dict(episode_id="art", duration_sec=1, captions=[], talk={}), [0], got.__setitem__, 1, reel.WEB)
    return got[0]


if __name__ == "__main__":
    out = reel.HERE / "build" / "art"
    out.mkdir(parents=True, exist_ok=True)
    for name in SIZES:
        (out / f"{name}.jpg").write_bytes(picture(name))
        print(out / f"{name}.jpg")
