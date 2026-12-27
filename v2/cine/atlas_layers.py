"""Maps: turns an episode's map layers into timed 3D items, and prepares real terrain for each view.

Heights and sea depths: AWS Terrain Tiles (Terrarium; Tilezen/Mapzen, built from SRTM, GMTED2010, ETOPO1 and others).
Coastlines, lakes and rivers: Natural Earth (public domain). Everything is downloaded once and kept in build/atlas.
"""
import hashlib
import io
import json
import math
import os
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = Path(os.environ.get("CINE_BUILD", HERE / "build"))
DATA, ATLAS = BUILD / "geodata", BUILD / "atlas"
TILES = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/{}.geojson"
CREDIT = "Relief: AWS Terrain Tiles (Mapzen/Tilezen; SRTM, GMTED2010, ETOPO1). Coasts and rivers: Natural Earth (public domain)."
MARGIN, TEX_W = 1.75, 2048           # terrain drawn beyond the framed width; texture width in pixels

PLACES = {
    "Carthage": (10.32, 36.85), "Rome": (12.5, 41.9), "New Carthage": (-0.98, 37.6), "Saguntum": (-0.27, 39.68),
    "Gades": (-6.29, 36.53), "Lilybaeum": (12.43, 37.8), "Ebro": (0.8, 40.8), "Pyrenees": (2.9, 42.45),
    "Rhone": (4.65, 43.95), "Alps": (6.9, 45.1), "Taurini": (7.68, 45.07), "Placentia": (9.7, 45.05),
    "Trebia": (9.55, 44.95), "Arno": (10.9, 43.72), "Trasimene": (12.1, 43.15), "Cannae": (16.13, 41.31),
    "Capua": (14.25, 41.08), "Venusia": (15.81, 40.96), "Zama": (9.45, 36.3), "Syracuse": (15.29, 37.07),
    "Picenum": (13.6, 43.2), "Arpi": (15.6, 41.55), "Campania": (14.4, 41.05), "Gerunium": (14.95, 41.75),
}
REGIONS = {
    "rome_italy": [[(7.4, 44.0), (9.5, 44.2), (12.4, 44.3), (13.6, 43.6), (14.6, 42.2), (16.5, 41.5), (18.7, 40.2), (16.7, 37.6), (15.4, 37.8), (15.6, 39.8), (12.0, 41.4), (10.2, 42.9), (8.6, 44.2)]],
    "sicily": [[(12.2, 38.3), (13.5, 38.4), (15.7, 38.3), (15.4, 36.5), (12.2, 37.4)]],
    "sardinia_corsica": [[(8.0, 39.0), (9.9, 38.8), (9.9, 41.3), (9.6, 43.1), (8.4, 43.1), (8.0, 41.0)]],
    "carthage_africa": [[(7.5, 37.3), (11.3, 37.3), (11.3, 33.5), (8.2, 33.5), (7.5, 35.5)]],
    "barcid_spain": [[(-7.6, 36.0), (-6.8, 38.4), (-3.5, 39.4), (-0.6, 39.9), (0.3, 40.6), (0.9, 40.7), (0.2, 38.6), (-0.8, 37.5), (-2.2, 36.6), (-5.4, 35.9)]],
    "po_valley": [[(7.2, 44.5), (7.4, 45.7), (9.0, 46.0), (11.5, 45.7), (12.6, 45.2), (12.3, 44.3), (9.5, 44.6)]],
    "south_defect": [[(13.9, 41.3), (14.6, 41.4), (15.4, 41.6), (16.3, 41.0), (17.2, 40.5), (16.6, 39.8), (16.2, 38.0), (15.6, 38.0), (15.7, 39.5), (14.7, 40.3), (13.9, 41.0)]],
}
LABELS = [("Mediterranean Sea", (5.5, 38.6), 46), ("Tyrrhenian Sea", (11.6, 40.0), 34), ("Adriatic Sea", (15.4, 42.9), 34),
          ("Ionian Sea", (18.5, 38.4), 30), ("HISPANIA", (-3.5, 40.0), 40), ("GALLIA", (3.0, 46.0), 40),
          ("ITALIA", (14.0, 42.2), 38), ("AFRICA", (8.0, 34.8), 40), ("Sicilia", (14.1, 37.55), 28)]
FIELD_LABELS = [("Adriatic Sea", (16.40, 41.40), 40), ("APULIA", (15.85, 41.12), 36)]
COLORS = {"rome": "#b22222", "carthage": "#2f55b0", "macedon": "#9a35d6", "persia": "#1c9a52", "gold": "#d6a93e", "ink": "#4a3a2a"}
TOKENS = {"rome": "principes", "carthage": "hannibal", "macedon": "alexander", "persia": "persian_horse", "gold": "numidian_rome", "ink": "numidian"}


# ------------------------------------------------------------------ short names a script can use, as real layers
def _t(key, color, *a):
    return ("tint", key, color, *a)


BLUE = "carthage"
NAMED = {
    "first_war": [("date", "264 BC"), _t("carthage_africa", BLUE), _t("rome_italy", "rome"), _t("sicily", "gold", "grow"), ("box", ["The prize: Sicily", "First Punic War, 264 - 241 BC"])],
    "sicily_lost": [("date", "241 - 237 BC"), _t("carthage_africa", BLUE), _t("rome_italy", "rome"), _t("sicily", "rome", "grow"), _t("sardinia_corsica", "rome", "grow"), ("box", ["Rome takes Sicily (241 BC)", "then Sardinia and Corsica (238 BC)"])],
    "spain_barcid": [_t("carthage_africa", BLUE), _t("barcid_spain", BLUE, "grow"), _t("rome_italy", "rome")],
    "hamilcar": [("date", "237 BC"), ("route", ["Carthage", (5.0, 37.2), (-2.0, 36.4), "Gades"], BLUE), ("box", ["Hamilcar Barca", "builds a Carthaginian empire in Spain"])],
    "carthage": [("mark", "Carthage", "Carthage", BLUE)], "rome": [("mark", "Rome", "Rome", "rome")],
    "new_carthage": [("mark", "New Carthage", "New Carthage", BLUE, "l")],
    "saguntum": [("date", "219 BC"), ("mark", "Saguntum", "Saguntum", "rome"), ("pulse", "Saguntum")],
    "rome_plan": [("date", "218 BC"), _t("rome_italy", "rome"), _t("carthage_africa", BLUE), _t("barcid_spain", BLUE), ("route", ["Rome", (9.0, 41.0), (4.0, 40.2), (1.2, 40.6)], "rome"), ("route", ["Lilybaeum", (11.4, 37.5), "Carthage"], "rome"), ("box", ["Rome's plan, 218 BC", "one army to Spain, one to Africa"])],
    "route_alps": [("date", "218 BC"), _t("rome_italy", "rome"), _t("barcid_spain", BLUE), ("mark", "New Carthage", "New Carthage", BLUE, "l"), ("route", ["New Carthage", (-0.3, 39.2), "Ebro", "Pyrenees", (3.4, 43.3), "Rhone", (5.7, 44.6), "Alps", "Taurini", "Placentia"], BLUE), ("mark", "Rhone", "Rh\u00f4ne", BLUE, "l")],
    "route_alps_zoom": [("date", "Autumn 218 BC"), _t("rome_italy", "rome"), ("route", [(3.6, 43.5), "Rhone", (5.7, 44.6), "Alps", "Taurini", "Placentia"], BLUE), ("mark", "Alps", "The pass? (unknown)", BLUE)],
    "army_count": [("box", ["Arrived in Italy (Polybius)", "20,000 infantry, 6,000 cavalry"])],
    "trebia": [("date", "December 218 BC"), _t("rome_italy", "rome"), ("swords", "Trebia", "Trebia")],
    "gauls_join": [_t("po_valley", BLUE, "grow"), ("box", ["Gallic tribes of the north", "join Hannibal"])],
    "trasimene": [("date", "June 217 BC"), ("route", ["Placentia", (10.4, 44.4), (10.7, 43.95), "Arno", (11.6, 43.4), "Trasimene"], BLUE)],
    "trasimene_hit": [("date", "June 217 BC"), ("route", ["Placentia", (10.4, 44.4), (10.7, 43.95), "Arno", (11.6, 43.4), "Trasimene"], BLUE), ("swords", "Trasimene", "Lake Trasimene"), ("box", ["About 15,000 Romans killed", "Consul Flaminius among them"])],
    "fabius_shadow": [("date", "217 BC"), _t("rome_italy", "rome"), ("route", ["Trasimene", "Picenum", (14.6, 42.3), "Arpi", "Gerunium", "Campania"], BLUE), ("box", ["Fabius follows", "but never fights"])],
    "hannibal_raids": [("pulse", "Picenum"), ("pulse", "Arpi"), ("pulse", "Campania")],
    "consuls": [("date", "216 BC"), _t("rome_italy", "rome"), ("box", ["Consuls for 216 BC", "Lucius Aemilius Paullus", "Gaius Terentius Varro"])],
    "eight_legions": [("date", "216 BC"), _t("rome_italy", "rome"), ("box", ["8 Roman legions + 8 allied", "About 80,000 infantry", "and 6,000 cavalry (Polybius)"])],
    "cannae_depot": [("date", "Summer 216 BC"), ("mark", "Cannae", "Cannae", BLUE), ("mark", "Venusia", "Venusia", "ink", "l"), ("mark", "Arpi", "Arpi", "ink", "l"), ("box", ["Hannibal seizes", "the Roman supply depot at Cannae"])],
    "romans_arrive": [("route", [(15.2, 41.75), (15.75, 41.5), (16.0, 41.38)], "rome"), ("box", ["Hannibal's army", "about 40,000 infantry and 10,000 cavalry"])],
    "field": [("date", "2 August 216 BC"), ("mark", "Cannae", "Cannae", "ink", "l"), ("pulse", (16.08, 41.28))],
    "losses": [("date", "2 August 216 BC"), ("box", ["Romans and allies killed", "Polybius: 70,000", "Livy: 45,500 infantry + 2,700 cavalry"])],
    "carthage_losses": [("box", ["Hannibal's losses", "Polybius: about 5,700"])],
    "rings": [("date", "216 BC"), _t("carthage_africa", BLUE), ("route", ["Cannae", (17.2, 39.0), (16.0, 37.3), (12.8, 37.0), "Carthage"], "gold"), ("mark", "Carthage", "Carthage", BLUE), ("box", ["Mago pours out the gold rings", "on the floor of Carthage's senate"])],
    "defections": [("date", "216 - 215 BC"), _t("rome_italy", "rome"), _t("south_defect", BLUE, "grow"), ("mark", "Capua", "Capua", BLUE, "l"), ("mark", "Rome", "Rome", "rome")],
    "zama": [("date", "204 - 202 BC"), _t("carthage_africa", BLUE), _t("rome_italy", "rome"), _t("sicily", "rome"), ("route", ["Lilybaeum", (11.2, 37.6), (10.4, 37.1)], "rome"), ("mark", "Carthage", "Carthage", BLUE), ("swords", "Zama", "Zama, 202 BC")],
    "title_cannae": [("date", "216 BC"), ("pulse", "Cannae"), ("title", "CANNAE", "2 August 216 BC")],
}


def expand(layers):
    out, seen = [], set()
    for x in layers:
        for item in ([x] if isinstance(x, tuple) else NAMED.get(x, [])):
            tag = item[0] if item[0] == "date" else repr(item[:2])
            if tag not in seen:
                seen.add(tag)
                out.append(item)
    if any(x[0] == "title" for x in out):
        out = [x for x in out if x[0] != "date"]
    return out


def said_at(name, cues):
    """Second at which a place or name is spoken, so the picture can arrive with the word."""
    for b, e, text in cues:
        i = text.lower().find(name.lower())
        if i >= 0:
            return b + (e - b) * i / max(1, len(text))
    return None


def items(layers, cues, dur, places):
    """Layer tuples -> timed items for the 3D map. Named things appear as they are spoken, others in reading order."""
    out, slot = [], 0
    named = {x[1]: re.split(r"[,(]", x[2])[0].strip() for x in layers if x[0] == "mark"}                  # what the plate on a place says
    at = lambda p: list(places[p] if isinstance(p, str) else p)  # noqa: E731
    starts = [x[1][0] for x in layers if x[0] == "route"]
    for item in expand(layers):
        kind, t0 = item[0], min(0.45 * dur, 0.4 + slot * 1.3)
        color = lambda i: item[i] if len(item) > i else "ink"  # noqa: E731
        if kind == "tint":
            out.append(dict(k="tint", region=item[1], color=COLORS[item[2]], t0=t0 + 0.6 if "grow" in item else -9))
            continue
        spoken = None
        if kind in ("mark", "swords"):
            spoken = said_at(re.split(r"[,(]", item[2])[0].strip(), cues)
        elif kind == "route":
            stops = [p for p in item[1] if isinstance(p, str)]
            told = [said_at(p, cues) for p in stops[:1]] + [said_at(named[p], cues) for p in stops[1:-1] if p in named]      # a road with a name on it comes when that name is spoken
            spoken = next((s for s in told if s is not None), None)
        if spoken is not None:
            t0 = max(0.3, min(spoken - 0.25, dur * 0.72))
        elif kind == "mark" and item[1] in starts:                             # who sets out is there before he goes
            t0 = 0.3
        if kind == "mark":
            out.append(dict(k="mark", at=at(item[1]), label=item[2], color=COLORS[color(3)], t0=t0))
        elif kind == "swords":
            out.append(dict(k="swords", at=at(item[1]), label=item[2], t0=t0))
        elif kind == "pulse":
            out.append(dict(k="pulse", at=at(item[1]), t0=0.3))
        elif kind == "route":
            t0 = min(t0, dur * 0.45)
            out.append(dict(k="route", pts=[at(p) for p in item[1]], color=COLORS[item[2]], token=TOKENS[item[2]], plan="plan" in item[3:], t0=t0, t1=min(dur - 1.0, t0 + max(min(4.0, dur * 0.42), dur * 0.5) if dur < 8 else max(4.0, dur * 0.5))))
        elif kind == "box":
            out.append(dict(k="box", lines=list(item[1]), t0=max(t0, 1.6)))
        elif kind == "title":
            out.append(dict(k="title", big=item[1], small=item[2], t0=0.35))
        elif kind == "date":
            out.append(dict(k="date", text=item[1], t0=0.3))
            continue
        slot += 1
    return out


# ------------------------------------------------------------------ terrain
def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "map-render/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def _cached(name, url):
    f = DATA / name
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name(f"{f.name}.{os.getpid()}.tmp")
        tmp.write_bytes(_get(url))
        os.replace(tmp, f)
    return f


def _tile(z, x, y):
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(io.BytesIO(_cached(f"tiles/{z}-{x}-{y}.png", TILES.format(z=z, x=x, y=y)).read_bytes())).convert("RGB"), np.float32)
    return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768


@lru_cache(None)
def _features(name):
    return json.loads(_cached(name + ".geojson", NE.format(name)).read_text(encoding="utf-8"))["features"]


class View:
    """Equirectangular view centred on (lon, lat); the frame is km wide, the terrain MARGIN times that. 100 units = frame width."""

    def __init__(self, lon, lat, km):
        self.lon, self.lat, self.km = lon, lat, km
        self.w, self.h = TEX_W, TEX_W * 3 // 4
        self.px = self.w / (km * MARGIN)
        self.kx = math.cos(math.radians(lat)) * 111.32

    def pix(self, lon, lat):
        return (lon - self.lon) * self.kx * self.px + self.w / 2, -(lat - self.lat) * 110.57 * self.px + self.h / 2

    def unit(self, lon, lat):
        k = 100 / self.km
        return round((lon - self.lon) * self.kx * k, 3), round(-(lat - self.lat) * 110.57 * k, 3)


def _heights(v):
    """Real elevation and sea depth (metres) resampled from web-mercator tiles onto the view."""
    import numpy as np
    from scipy.ndimage import gaussian_filter, map_coordinates
    lon = v.lon + (np.arange(v.w) - v.w / 2) / v.px / v.kx
    lat = np.clip(v.lat - (np.arange(v.h) - v.h / 2) / v.px / 110.57, -84, 84)
    deg = lon[-1] - lon[0]
    z = max(2, min(11, math.ceil(math.log2(v.w * 360 / deg / 256))))
    n = 2 ** z * 256
    X = (lon + 180) / 360 * n
    r = np.radians(lat)
    Y = (1 - np.log(np.tan(r) + 1 / np.cos(r)) / np.pi) / 2 * n
    x0, x1, y0, y1 = int(X[0] // 256), int(X[-1] // 256), int(Y[0] // 256), int(Y[-1] // 256)
    jobs = [(z, x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    with ThreadPoolExecutor(12) as pool:
        tiles = list(pool.map(lambda a: _tile(a[0], a[1] % 2 ** z, a[2]), jobs))
    nx = x1 - x0 + 1
    big = np.concatenate([np.concatenate(tiles[i:i + nx], 1) for i in range(0, len(tiles), nx)], 0)
    yy, xx = np.meshgrid(Y - y0 * 256 - 0.5, X - x0 * 256 - 0.5, indexing="ij")
    h = map_coordinates(big, [yy, xx], order=1, mode="nearest").astype(np.float32)
    return 0.45 * gaussian_filter(h, v.w / 900) + 0.55 * gaussian_filter(h, v.w / 220)       # broad ranges first, fine ridges on top


def _rings(geom):
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"] if geom["type"] == "MultiPolygon" else []
    return polys


def _masks(v):
    """Land (with lakes cut out) and rivers, antialiased."""
    from PIL import Image, ImageDraw
    s, res = 2, "10m" if v.km < 1600 else "50m"
    west, east = v.lon - v.w / 2 / v.px / v.kx, v.lon + v.w / 2 / v.px / v.kx
    land = Image.new("L", (v.w * s, v.h * s), 0)
    d = ImageDraw.Draw(land)
    scale = lambda ring: [tuple(c * s for c in v.pix(x, y)) for x, y, *_ in ring]  # noqa: E731
    for name, fill in ((f"ne_{res}_land", 255), (f"ne_{res}_lakes", 0)):
        for f in _features(name):
            if fill == 0 and (f["properties"].get("scalerank") or 9) > (5 if v.km < 1600 else 2):
                continue
            for poly in _rings(f["geometry"]):
                xs = [p[0] for p in poly[0]]
                if max(xs) < west or min(xs) > east:
                    continue
                d.polygon(scale(poly[0]), fill=fill)
                for hole in poly[1:]:
                    d.polygon(scale(hole), fill=255 - fill)
    river = Image.new("L", (v.w * s, v.h * s), 0)
    d = ImageDraw.Draw(river)
    for f in _features("ne_10m_rivers_lake_centerlines"):
        g, rank = f["geometry"], f["properties"].get("scalerank") or 9
        if not g or rank > (9 if v.km < 700 else 7 if v.km < 1600 else 5):
            continue
        for ln in [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]:
            pts = scale(ln)
            if len(pts) > 1 and max(p[0] for p in pts) > 0 and min(p[0] for p in pts) < v.w * s:
                d.line(pts, fill=255, width=max(2, round((9 - rank) * 0.75 + (4 if v.km < 700 else 1))), joint="curve")
    return land.resize((v.w, v.h), Image.BOX), river.resize((v.w, v.h), Image.BOX)


def prepare(view, regions):
    """Write the textures for one map view into build/atlas. Returns what the page needs to load them."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    v = View(*view)
    ATLAS.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(json.dumps([view, MARGIN, TEX_W, 4]).encode()).hexdigest()[:10]
    meta = ATLAS / f"{key}.json"
    if not meta.exists():
        land, river = _masks(v)
        h = _heights(v)
        m = np.asarray(land, np.float32) / 255
        h = np.where(m > 0.5, np.maximum(h, 4), np.minimum(h, -4))       # the coastline decides what is land
        top = max(250.0, float(np.percentile(h[m > 0.5], 99.7)) if (m > 0.5).any() else 250.0)
        near = np.asarray(land.filter(ImageFilter.GaussianBlur(v.w / 130)), np.uint8)
        Image.merge("RGB", (land, river, Image.fromarray(near))).save(ATLAS / f"{key}-mask.png")
        np.clip(h, -8000, 8900).astype("<f4").tofile(ATLAS / f"{key}-h.bin")
        meta.write_text(json.dumps(dict(top=top)))
    tints = {}
    for name, rings in regions.items():
        tag = hashlib.sha1(json.dumps([key, rings]).encode()).hexdigest()[:10]
        f = ATLAS / f"r-{tag}.png"
        if not f.exists():
            img = Image.new("L", (v.w, v.h), 0)
            d = ImageDraw.Draw(img)
            for ring in rings:
                d.polygon([v.pix(*p) for p in ring], fill=255)
            img.filter(ImageFilter.GaussianBlur(v.w / 85)).save(f)       # the 50% line of the blur is a rounded border
        tints[name] = f.name
    return dict(key=key, w=v.w, h=v.h, margin=MARGIN, top=json.loads(meta.read_text())["top"], tints=tints)


def scene(vis, cues, dur, episode):
    """Everything the page needs for one map scene."""
    places = {**PLACES, **getattr(episode, "PLACES", {})}
    regions = {**REGIONS, **getattr(episode, "REGIONS", {})}
    view = vis[1]
    v, its = View(*view), items(vis[2], cues, dur, places)
    for it in its:
        if "at" in it:
            it["at"] = v.unit(*it["at"])
        if "pts" in it:
            it["pts"] = [v.unit(*p) for p in it["pts"]]
    labels = LABELS + list(getattr(episode, "MAP_LABELS", []))
    if view[2] < 300:
        labels = getattr(episode, "FIELD_LABELS", None) or (FIELD_LABELS if abs(view[0] - 16) < 2 else [])
    used = {it["region"] for it in its if it["k"] == "tint"}
    return dict(items=its, geo=prepare(view, {k: regions[k] for k in sorted(used)}), names=[[t, *v.unit(*p), s] for t, p, s in labels])
