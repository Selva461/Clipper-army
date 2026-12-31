"""Emperors at War film engine: turns an episode's script and block states into a 3D battle film. No AI calls.

    python render.py zama                     every scene, 1920x1080
    python render.py zama --scenes 0,1,16     some scenes
    python render.py zama --short zama_elephants     a native vertical Short, 1080x1920
    python render.py zama --still 16:4.5      one picture (scene 16, 4.5 s in)

A headless Chrome or Edge draws the frames on the graphics card and posts them to this script, which feeds ffmpeg.
Finished scenes are kept with a fingerprint of everything that went into them, so after a shutdown the next run
carries on where it stopped.
"""
import argparse
import hashlib
import importlib
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import atlas_layers  # noqa: E402
import casting  # noqa: E402
import library  # noqa: E402
import voice  # noqa: E402

FPS = 30
CHAPTER_S, PAD_S = 3.8, 0.45
BUILD = Path(os.environ.get("CINE_BUILD", HERE / "build"))
TYPES = {".html": "text/html", ".js": "text/javascript", ".woff2": "font/woff2", ".json": "application/json", ".png": "image/png", ".bin": "application/octet-stream"}


# ------------------------------------------------------------------ episode -> job
def css(c):
    return "#%02x%02x%02x" % tuple(min(255, int(v * 1.25 + 18)) for v in c)


def crescent(state, n=11):
    """The old diagram drew Cannae's Gallic crescent from two numbers; give each of its companies a block of its own."""
    s = {k: v for k, v in state.items() if k not in ("cres", "bulge")}
    if "cres" in state:
        cy, alpha, bulge = state["cres"][1], state["cres"][4], state["bulge"][0]
        for k in range(n):
            u = k / (n - 1)
            s[f"cres{k}"] = (700 + u * 520, cy - bulge * (1 - (2 * u - 1) ** 2), 50, 74, alpha)
        if "han" in s:
            s["han"] = (960, cy - bulge + 75, 0, 0, s["han"][4])
    return s


LOADED = {}


def load(name):
    """An episode with its on-screen words (`{LIKE THIS}` in the narration) taken out of the spoken text into BEATS."""
    if name not in LOADED:
        LOADED[name] = library.load(name) if (library.BATTLES / f"{name}.txt").exists() else importlib.import_module(f"episodes.{name}")
    ep = LOADED[name]
    if not hasattr(ep, "BEATS"):
        parts = [(vis, *voice.split_beats(text)) for vis, text in ep.SEGMENTS]
        ep.BEATS = [beats for _, _, beats in parts]
        ep.SEGMENTS = [(vis, spoken) for vis, spoken, _ in parts]
    return ep


def out_front(state, unit, north, north_units):
    """Where a commander stands: just ahead of the men he leads, or among their first rows when the enemy is close."""
    x, y, w, h, alpha = state[unit]
    ahead, edge = (1, y + h / 2) if north else (-1, y - h / 2)
    foes = [v for k, v in state.items() if (k in north_units) != north and v[4] > 0.1 and v[2] > 0 and abs(v[0] - x) < (v[2] + w) / 2]
    gap = min((ahead * (v[1] - ahead * v[3] / 2 - edge) for v in foes), default=999)
    close = gap <= 70                                              # then the two commanders stand a little apart, not on one spot
    return (x + (w * 0.1 * ahead if close else 0), edge + ahead * (-9 if close else 26), 0, 0, alpha)


def battle_job(ep_name, battle):
    cast = casting.CAST.get(ep_name) or casting.default_cast(battle)
    phases, order = {}, cast["order"]
    characters = cast.get("characters", {})
    states = [s for p in battle["phases"].values() for s in p[:2]]
    battle_only = {k for s in states for k, v in s.items() if v[2] == 0 and k not in ("cres", "bulge")} - set(characters)     # leaders nobody cast
    for name, (a, b, arrows, caps) in battle["phases"].items():
        hint = cast["scenes"].get(name, {})
        upto = order.index(hint["after"]) + 1 if "after" in hint else order.index(name) if name in order else 0
        a, b = crescent(a), crescent(b)
        for key, who in characters.items():
            if "leads" in who:
                a[key], b[key] = (out_front(s, who["leads"], who["leads"] in cast["north"], cast["north"]) for s in (a, b))
        gone = set(hint.get("lost", ())) - set(hint.get("down", ()))      # main characters who fell in an earlier phase
        if "on" in hint:                                             # a commander rides off with his men
            hint = {**hint, "on": {**hint["on"], **{k: hint["on"][who["leads"]] for k, who in characters.items() if who.get("leads") in hint["on"]}}}
        for s in (a, b):
            for key in [k for k in s if k in battle_only]:
                del s[key]
            for key in gone:
                s[key] = (*s[key][:4], 0)
        phases[name] = dict(a=a, b=b, arrows=arrows, history=order[:upto], **{k: hint[k] for k in ("exit", "flows", "paths", "secret", "lanes", "through", "on", "down", "takes") if k in hint})
    colors = dict(battle["colors"])
    labels = {k: v for k, v in {**battle["labels"], **cast.get("labels", {})}.items() if v}
    units = {**cast["units"], **{k: who["look"] for k, who in characters.items()}}
    north = cast["north"] | {k for k, who in characters.items() if who.get("leads") in cast["north"]}
    looks = {n: dict(casting.LOOKS[n], tag=css(next(colors[k] for k, u in units.items() if u == n and k in colors)) if any(u == n and k in colors for k, u in units.items()) else None) for n in set(units.values())}
    teams = [dict(name=n, color=c) for n, c in cast.get("teams", [])]            # north, south: one colour each, everywhere
    side = {k: 0 if k in north else 1 for k in units}
    tags = {k: teams[side[k]]["color"] if teams else css(colors.get(k, (214, 178, 98))) for k in units}
    for who in characters.values():                              # in this battle he fights on foot, with a shield, whatever he rides elsewhere
        if who.get("afoot"):
            looks[who["look"]] = {k: v for k, v in looks[who["look"]].items() if k not in ("mount", "coat", "mane", "cloth", "oneCoat")} | ({} if looks[who["look"]].get("queen") else {"shield": casting.sh("oval", who["afoot"], library.GOLD)}) | {"afoot": True}
    if teams:
        for n, look in looks.items():
            look["tag"] = next(teams[side[k]]["color"] for k, u in units.items() if u == n)
    looks.update({f"{h} portrait": {k: v for k, v in casting.LOOKS[h].items() if k != "mount"} | {"portrait": True} for h in casting.HEROES})
    return dict(fps=FPS, phases=phases, units=units, looks=looks, labels=labels, tags=tags, teams=teams, alias=cast["alias"], leaders={k: who["name"] for k, who in characters.items()},
                sides=side, ground=cast.get("ground", "dry"), hills=cast.get("hills", 1), seed=cast.get("seed", 1),
                river=battle.get("river"), **{k: cast[k] for k in ("props", "ridge", "lake", "set") if k in cast})


def words_of(cues, per=3):
    """Spoken words in groups of up to three, timed by length inside each sentence (the voice gives sentence times)."""
    groups = []
    for b, e, text in cues:
        ws = text.split()
        weight = [len(re.sub(r"\W", "", w)) + 1.6 + (2.4 if w[-1] in ",;:" else 0) for w in ws]
        t, total, timed = b, sum(weight), []
        for w, k in zip(ws, weight):
            dt = (e - b) * k / total
            timed.append(dict(s=w, t0=round(t, 3), t1=round(t + dt, 3)))
            t += dt
        i = 0
        while i < len(timed):
            g = [timed[i]]
            i += 1
            while i < len(timed) and len(g) < per and g[-1]["s"][-1] not in ",.;:?!" and len(" ".join(x["s"] for x in g + [timed[i]])) <= 17:
                g.append(timed[i])
                i += 1
            groups.append(dict(t0=g[0]["t0"], t1=g[-1]["t1"], w=g))
    return groups


def scenes_for(episode, cast, lead=0.15):
    """One scene per narration segment. Scene length = its narration, as in the old engine, so the sound timeline is unchanged."""
    out, first_battle = [], True
    moods = cast["scenes"]
    for i, (vis, text) in enumerate(episode.SEGMENTS):
        kind = vis[0]
        dur = CHAPTER_S if kind == "chapter" else voice.duration(text) + PAD_S
        cues = [[b + lead, e + lead, s] for b, e, s in voice.spans(text)] if text else []
        s = dict(index=i, kind=kind, dur=round(dur * FPS) / FPS, cues=cues, clock=i * 40.0)
        if kind == "battle":
            s.update(phase=vis[1], mood=moods.get(vis[1], {}).get("mood", "day"), caps=episode.BATTLE["phases"][vis[1]][3], first=first_battle)
            first_battle = False
        elif kind == "board":
            late = [what for what, _, last, _ in vis[3] if last >= len(cues)]
            if late:
                raise ValueError(f"scene {vis[2]} has {len(cues)} sentences, so {late[0]} cannot be heard after them")
            s.update(stage=vis[1], board=vis[2], sounds=vis[3], print=stage_print(vis[1]))
        elif kind == "map":
            s.update(atlas_layers.scene(vis, cues, s["dur"], episode))
        elif kind == "chapter":
            num, _, name = vis[1].partition(": ")
            s.update(num=num, name=name, phase=cast.get("quote") or cast["order"][0], mood="dawn", fadeIn=True, fadeOut=True)
        elif kind == "quote":
            s.update(text=vis[1].strip("\u201c\u201d"), source=vis[2], hero=vis[3] if len(vis) > 3 else None, phase=cast.get("quote") or cast["order"][0], mood="dawn", fadeIn=True, fadeOut=True)
        elif kind == "hero":
            s.update(hero=vis[1], name=vis[2], line=vis[3], phase=vis[4], mood="dawn")
        s["beats"] = [dict(t0=cues[min(n, len(cues) - 1)][0], text=words.lstrip("^* "), top=words.startswith("^"), **({"near": True} if words.startswith("*") else {})) for n, words in episode.BEATS[i]] if cues else []
        out.append(s)
    if out:
        out[-1]["fadeOut"] = True
    return out


def shorts_of(ep_name, episode):
    """Every vertical Short this battle can give: the ones written as Shorts, the episode's own ones, then the extra cuts in casting.SHORTS.
    A written one brings its own story (`told`), so its scene numbers follow after the long film's."""
    n = len(episode.SEGMENTS)
    told = [dict(name=f"{ep_name}_{name}", scenes=list(range(n, n + len(story))), hook=hook, title=title, told=story) for name, story, hook, title in casting.TOLD.get(ep_name, [])]
    own = [dict(name=n, scenes=idx, hook=hook, title=hook) for n, idx, hook in episode.SHORTS]
    return told + own + [dict(name=f"{ep_name}_{n}", scenes=idx, hook=hook, title=title) for n, idx, hook, title in casting.SHORTS.get(ep_name, [])]


def asked(ep_name, episode, short):
    """(episode, scene numbers) as this Short tells it. A Short is seen on its own, so it can open with a question of its own.
    It is spoken over the Short's first scene. If that is a map, it gets a battle to look at first, because an empty map holds nobody."""
    chosen = next(s for s in shorts_of(ep_name, episode) if s["name"] == short)
    scenes = chosen["scenes"]
    if "told" in chosen:
        own = types.SimpleNamespace(**vars(episode))
        parts = [(vis, *voice.split_beats(text)) for vis, text in chosen["told"]]
        own.SEGMENTS, own.BEATS = [*episode.SEGMENTS, *((vis, spoken) for vis, spoken, _ in parts)], [*episode.BEATS, *(beats for *_, beats in parts)]
        return own, scenes
    ask = getattr(episode, "ASKS", {}).get(short)
    if not ask:
        return episode, scenes
    first, later = scenes[0], len(voice.sentences(ask))
    own = types.SimpleNamespace(**vars(episode))
    own.SEGMENTS, own.BEATS = list(episode.SEGMENTS), list(episode.BEATS)
    if episode.SEGMENTS[first][0][0] == "map":
        look = next((vis for vis in (episode.SEGMENTS[i][0] for i in scenes) if vis[0] == "battle"), episode.SEGMENTS[casting.THUMBS[ep_name][0]][0])
        own.SEGMENTS.append((look, ask))
        own.BEATS.append([])
        return own, [len(own.SEGMENTS) - 1, *scenes]
    own.SEGMENTS[first] = (episode.SEGMENTS[first][0], f"{ask} {episode.SEGMENTS[first][1]}")
    own.BEATS[first] = [(n + later, words) for n, words in episode.BEATS[first]]
    return own, scenes


def brief_of(job, picks):
    """The whole battle in a few minutes: scenes of the long film, and at the very end the channel's name and a fade."""
    scenes = [job["scenes"][i] for i in picks]
    return {**job, "scenes": scenes[:-1] + [{**scenes[-1], "fadeOut": True, "end": ["Emperors at War", "More battles on the channel"], "dur": round((scenes[-1]["dur"] + 2) * FPS) / FPS}]}


def make_job(ep_name, quality="film", size=(1920, 1080), short=None, extra=None):
    episode = load(ep_name)
    voice.SPEED = getattr(episode, "SPEED", voice.USUAL)
    cast = casting.CAST.get(ep_name) or casting.default_cast(episode.BATTLE)
    if short:
        episode, idx = asked(ep_name, episode, short)
    scenes = scenes_for(episode, cast)
    if short:
        hook = next(s["hook"] for s in shorts_of(ep_name, episode) if s["name"] == short)
        scenes = [scenes[i] for i in idx]
        t = 0.0
        for k, s in enumerate(scenes):
            s.update(words=words_of(s["cues"]), hook=hook if k == 0 else "", hookEnd=2.5 if s["kind"] == "board" else 3.2, fadeIn=False, fadeOut=False, first=k == 0)
            t += s["dur"]
        for a, b in zip(scenes, scenes[1:]):
            if a["kind"] == b["kind"] == "board":                     # a planned set moves on from one scene into the next, so each knows its neighbour
                b["before"], a["after"] = {n: a[n] for n in ("board", "dur", "cues")}, b["board"]
        whole = getattr(episode, "LONG", True) or getattr(episode, "BRIEF", None)
        if short in getattr(episode, "MOVING", ()):
            for s in scenes:
                s["glide"] = True
        scenes[-1]["end"] = ["Emperors at War", "Full battle on the channel" if whole else "More battles on the channel"]
        scenes[-1]["dur"] = round((scenes[-1]["dur"] + (0.9 if scenes[-1]["kind"] == "board" else 1.6)) * FPS) / FPS     # a planned Short ends quickly: its last picture leads back to its first
    battle = battle_job(ep_name, episode.BATTLE)
    for phase, only in cast.get("only", {}).items():     # made for one Short: the other videos of this battle don't know it, so they stay finished
        if short != only:
            del battle["phases"][phase]
    return dict(w=size[0], h=size[1], fps=FPS, quality=quality, q={**json.loads(os.environ.get("CINE_Q") or "{}"), **(extra or {})}, battle=battle, scenes=scenes,
                tokens={n: casting.LOOKS[n] for n in atlas_layers.TOKENS.values()})


# ------------------------------------------------------------------ browser
def browser_path():
    env = os.environ.get("CINE_BROWSER")
    pf = [os.environ.get(k, "") for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    spots = [env] + [str(Path(p) / sub) for p in pf if p for sub in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe")]
    spots += [shutil.which(n) for n in ("google-chrome", "chromium", "chromium-browser")] + ["/opt/pw-browsers/chromium"]
    found = next((s for s in spots if s and Path(s).is_file()), None)
    if not found:
        raise RuntimeError("No Chrome or Edge found. Set CINE_BROWSER to the browser's path.")
    return found


class Stuck(RuntimeError):
    """The browser stopped sending frames. A new browser can carry on from the first unfinished scene."""


class Farm:
    """Serves the engine to one browser and hands it frames to draw; frames come back in order through `frame`."""

    def __init__(self, job, atlas_dir):
        self.job, self.atlas_dir = json.dumps(job).encode(), Path(atlas_dir)
        self.want, self.got, self.dead = queue.Queue(), queue.Queue(maxsize=8), None
        farm = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                pass

            def reply(self, body, ctype="text/plain", code=200):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                path = self.path.split("?")[0]
                if path == "/job.json":
                    return self.reply(farm.job, "application/json")
                if path == "/next":
                    try:
                        return self.reply(json.dumps(farm.want.get(timeout=20)).encode(), "application/json")
                    except queue.Empty:
                        return self.reply(b"[]", "application/json")
                root = farm.atlas_dir if path.startswith("/atlas/") else HERE / "web"
                f = (root / (path[7:] if path.startswith("/atlas/") else path.lstrip("/") or "index.html")).resolve()
                if root.resolve() not in f.parents or not f.is_file():
                    return self.reply(b"not found", code=404)
                self.reply(f.read_bytes(), TYPES.get(f.suffix, "application/octet-stream"))

            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                if self.path == "/error":
                    farm.dead = body.decode(errors="replace")
                    farm.got.put(None)
                elif self.path == "/log":
                    print("  page:", body.decode(errors="replace"), flush=True)
                else:
                    farm.got.put(body)
                self.reply(b"ok")

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.server.handle_error = lambda *a: None if isinstance(sys.exc_info()[1], ConnectionError) else ThreadingHTTPServer.handle_error(self.server, *a)   # the browser hanging up is normal
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.profile = tempfile.mkdtemp(prefix="cine-")
        soft = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox"] if os.environ.get("CINE_SOFTWARE") else []
        self.proc = subprocess.Popen([browser_path(), "--headless=new", f"--user-data-dir={self.profile}", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                                      "--ignore-gpu-blocklist", "--force_high_performance_gpu", "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
                                      "--disable-gpu-watchdog", "--mute-audio", *soft, f"http://127.0.0.1:{self.server.server_port}/index.html?farm=1"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def frame(self, timeout=600):
        end = time.time() + timeout
        while True:
            try:
                f = self.got.get(timeout=2)
            except queue.Empty:
                if self.proc.poll() is not None:
                    raise Stuck(f"the browser closed (exit code {self.proc.returncode})") from None
                if time.time() > end:
                    raise Stuck(f"no frame for {timeout} s") from None
                continue
            if f is None:
                raise Stuck("the page stopped: " + str(self.dead))
            return f

    def close(self):
        self.proc.terminate()
        try:
            self.proc.wait(10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.server.shutdown()
        shutil.rmtree(self.profile, ignore_errors=True)


# ------------------------------------------------------------------ encode
def has_nvenc():
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:s=256x256:d=0.1", "-c:v", "h264_nvenc", "-f", "null", "-"], capture_output=True)
    return r.returncode == 0


def encoder(out, nvenc):
    codec = ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "23", "-b:v", "0", "-maxrate", "14M", "-bufsize", "28M"] if nvenc else \
            ["-c:v", "libx264", "-preset", "medium", "-crf", "17"]
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "mjpeg", "-framerate", str(FPS), "-i", "-",
                             "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p", *codec, "-profile:v", "high", "-g", "15",
                             "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-f", "mp4", str(out)], stdin=subprocess.PIPE)


# An engine that only learned to draw new things on the field draws every battle without those things exactly as before, so scenes
# already drawn by the older one stay good. (new print, old print, the new things)
# A change that alters how every man looks or where the camera stands, like the 23 Dec acting and phone cutting, gets no line here: its films are drawn again.
BETTER = {"redraw"}       # no battle has this, so nothing finished is drawn again: 24 Dec, turning on a curve, a heavier gallop, men out of step
SAME_PICTURE = [("36803e3d9d91269bc9b59327323d4e1f5ac6ded4", "98bb58aae570473bb8c65296700acfbf930c79ae", BETTER | {"queen"}),       # 25 Dec: men who roll down a slope, and less blur in planned sets
                ("98bb58aae570473bb8c65296700acfbf930c79ae", "c87b2ea879e18137193a25d9183f91cb8e35bba8", BETTER | {"queen"}),       # 24 Dec: planned sets (web/stage) and a finer ground for them; every other picture is unchanged
                ("c87b2ea879e18137193a25d9183f91cb8e35bba8", "f7ba4a2120e0e448bf1d260073d9a937e7a68b4b", BETTER | {"queen"}),       # 24 Dec: in a Short, charging riders come at the camera
                ("f7ba4a2120e0e448bf1d260073d9a937e7a68b4b", "694e00b40bbc6d3ba38adc19cda24028ee4b60bf", BETTER | {"queen"}),       # 24 Dec: an upright spear or flag stays upright whatever the arm does
                ("694e00b40bbc6d3ba38adc19cda24028ee4b60bf", "e091fe2f954e6d93e4bfd18435a90648fd210c71", BETTER | {"queen"}),       # 24 Dec: Shorts open on whoever comes at the camera; elephants run like elephants
                ("e091fe2f954e6d93e4bfd18435a90648fd210c71", "d2314b3cb9d39d4118dc0105b703758aa244faef", BETTER | {"queen"}),       # 24 Dec: elbows, bending trunks, blows, falls, a real gallop; finished films stay, those that should have it are drawn again on purpose
                ("d2314b3cb9d39d4118dc0105b703758aa244faef", "568ac154dabeb04608f0124e6d59f8a4cd788908", BETTER | {"queen"}),       # 24 Dec: a film opens low, on men who come at the camera; finished films stay
                ("568ac154dabeb04608f0124e6d59f8a4cd788908", "8b98b38fa3ee6f31ea274f242ed90c972029a761", BETTER | {"queen"}),       # 24 Dec: enemies no longer run through each other, no far waiting line in a fight; finished films stay
                ("8b98b38fa3ee6f31ea274f242ed90c972029a761", "f9c06a34ffe70d8323211dbe40b69230a4a19742", BETTER | {"queen"}),       # 24 Dec: the gliding camera of the test Short goes low along the first rank; nothing was drawn with it before
                ("f9c06a34ffe70d8323211dbe40b69230a4a19742", "6210a58e077ab256632bf2f79522d7639bed7bae", BETTER | {"queen"}),       # 24 Dec: soldiers can take axes, a blow in a portrait, a gliding camera; only battles that ask for them look different
                ("6210a58e077ab256632bf2f79522d7639bed7bae", "2dcab6f6fe20453d6ce38e3d8abd27384047aabe", BETTER | {"queen", "loaves"}),       # 24 Dec: fighters stagger, swords mark a fight seen from above
                ("2dcab6f6fe20453d6ce38e3d8abd27384047aabe", "296507394af6765890a3d5ab4ef42991a31c97b5", BETTER),       # 24 Dec: main characters move while they stand, faces, heavier falls
                ("296507394af6765890a3d5ab4ef42991a31c97b5", "df64d4fe57268ade2f7bdf1bd6ac58daee0942a4", {"stream"}),
                ("df64d4fe57268ade2f7bdf1bd6ac58daee0942a4", "9f48d0a1b3ec7d13072f2b7f6be33d0234e7547e", {"cover"}),       # only covers changed, and no scene has one
                ("9f48d0a1b3ec7d13072f2b7f6be33d0234e7547e", "f3c4cabfd3af80e86a70c46b92adc7db273de861", BETTER),
                ("f3c4cabfd3af80e86a70c46b92adc7db273de861", "bb21e408fd21352ed778377723496185c3130772", {"near", "forest"}),
                ("bb21e408fd21352ed778377723496185c3130772", "dded7e84c86844aab589c94c9592edbea2cacac9", {"turban"}),
                ("dded7e84c86844aab589c94c9592edbea2cacac9", "df7f2aa0b24239f9e80fe628c4dfb91f38337ca2", {"afoot"}),
                ("df7f2aa0b24239f9e80fe628c4dfb91f38337ca2", "33e800a3d3152f3efc7c0737dc6db54e6a1b6fa3", {"lake"}),
                ("33e800a3d3152f3efc7c0737dc6db54e6a1b6fa3", "5b769e720fc1737c744a31282250ea896a051002", {"ridge", "camel", "barding"}),
                ("ed7ce8cace710f25e1ad007c965058859838182d", "2c3e533709f9f2ec2928ad56b53aaf1b50ad3f97", {"wagons"}),
                ("2c3e533709f9f2ec2928ad56b53aaf1b50ad3f97", "1401e787e9fb22f8630a70597a6e11472b094a9e", None)]   # None: any thing at all, or bows


def engine_print():
    h = hashlib.sha1()
    for f in sorted((HERE / "web").glob("*.js")):
        h.update(f.read_bytes())
    return h.hexdigest()


def stage_print(name):
    """A planned scene is drawn again when its own set changes; no other battle notices."""
    return hashlib.sha1(b"".join((HERE / "web" / "stage" / f).read_bytes() for f in ("stage.js", "things.js", "ruin.js", "alesia_fall.js", f"{name}.js"))).hexdigest()


def fingerprint(job, k, engine):
    part = {key: v for key, v in job.items() if key != "scenes"}
    return hashlib.sha1(json.dumps([engine, part, job["scenes"][k]], sort_keys=True).encode()).hexdigest()


def render(job, out_dir, only=None):
    """Draw the scenes that are missing or out of date. Returns the scene files in order."""
    out_dir.mkdir(parents=True, exist_ok=True)
    engine = engine_print()
    battle = job.get("battle") or {}
    used = {*(battle.get("props") or {}), *({"ridge", "lake"} & set(battle)), *(k for look in battle.get("looks", {}).values() for k in ("camel", "barding", "afoot", "queen") if look.get(k)),
            *("turban" for look in battle.get("looks", {}).values() if look.get("helmet") == "turban"),
            *("near" for s in job["scenes"] for b in s.get("beats", []) if b.get("near"))}
    for new, before, things in SAME_PICTURE:
        if engine == new and (not used & things if things else "props" not in battle and not used):
            engine = before
    files = [out_dir / f"scene_{s['index']:02d}.mp4" for s in job["scenes"]]
    todo = [k for k, f in enumerate(files) if (only is None or k in only)
            and not (f.exists() and f.with_suffix(".id").exists() and f.with_suffix(".id").read_text() == fingerprint(job, k, engine))]
    if not todo:
        return files
    counts = {k: round(job["scenes"][k]["dur"] * FPS) for k in todo}
    nvenc, t0, total, stuck = has_nvenc(), time.time(), sum(counts.values()), {}
    while todo:
        farm = Farm(job, BUILD / "atlas")
        try:
            for k in todo:
                for i in range(counts[k]):
                    farm.want.put([k, i])
            farm.want.put(None)
            wait = 600                                          # loading the page and the first picture can be slow, the rest cannot
            while todo:
                k = todo[0]
                tmp = files[k].with_suffix(".part")
                enc = encoder(tmp, nvenc)
                try:
                    for _ in range(counts[k]):
                        enc.stdin.write(farm.frame(wait))
                        wait = 180
                finally:
                    enc.stdin.close()
                    code = enc.wait()
                if code:
                    raise RuntimeError(f"ffmpeg failed on scene {k}")
                os.replace(tmp, files[k])
                files[k].with_suffix(".id").write_text(fingerprint(job, k, engine))
                todo.pop(0)
                done = total - sum(counts[j] for j in todo)
                print(f"scene {k} done, {done}/{total} frames, {done / max(time.time() - t0, .001):.1f} a second", flush=True)
        except Stuck as e:
            k = todo[0]
            stuck[k] = stuck.get(k, 0) + 1
            if stuck[k] > 2:
                raise
            print(f"scene {k} got stuck ({e}), starting a new browser", flush=True)
        finally:
            farm.close()
    return files


def stills(job, picks, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    farm = Farm(job, BUILD / "atlas")
    try:
        for k, sec in picks:
            farm.want.put([k, min(round(sec * FPS), round(job["scenes"][k]["dur"] * FPS) - 1)])
        farm.want.put(None)
        for k, sec in picks:
            t0, f = time.time(), out_dir / f"still_{k:02d}_{sec:g}.jpg"
            f.write_bytes(farm.frame())
            print(f, round(time.time() - t0, 1), "s", flush=True)
    finally:
        farm.close()
    return [out_dir / f"still_{k:02d}_{sec:g}.jpg" for k, sec in picks]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--scenes")
    ap.add_argument("--short")
    ap.add_argument("--still", action="append", default=[], help="scene:seconds")
    ap.add_argument("--quality", default="film", choices=("film", "draft"))
    ap.add_argument("--sub", type=int, help="exposures per frame (motion blur)")
    ap.add_argument("--scale", type=float, default=1.0)
    a = ap.parse_args()
    size = (1080, 1920) if a.short else (1920, 1080)
    size = tuple(int(v * a.scale / 2) * 2 for v in size)
    job = make_job(a.episode, a.quality, size, a.short, {"sub": a.sub} if a.sub else None)
    out = BUILD / a.episode / (a.short or "scenes")
    if a.still:
        picks = [(int(s.split(":")[0]), float(s.split(":")[1])) for s in a.still]
        return stills(job, picks, BUILD / a.episode / "stills")
    render(job, out, {int(x) for x in a.scenes.split(",")} if a.scenes else None)


if __name__ == "__main__":
    main()
