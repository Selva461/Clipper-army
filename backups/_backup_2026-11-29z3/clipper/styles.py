"""Edit styles, learned from the reference clips (8 Reels by working clippers, sent Nov 2026).

What every reference has: a CONTEXT BLOCK on screen for the whole clip. It says who the streamer
is and what is happening, often with a word or two in CAPS and 1-2 emoji at the end
("<streamer> almost gets EATEN by an alligator in GTA 6 😂"). The references differ in where the
block sits, its colours and font, and whether there are word-by-word captions. So we vary those
across a day's clips instead of stamping every clip with one template:

  seam_block     facecam on top, gameplay below, white text boxes on the seam (the Instagram text
                 look), optional red quote tag above, thin accent line on the seam, captions under the
                 box two words at a time with the spoken word in green
  seam_captions  same split, black title box on the seam, big white outlined captions under it
  karaoke        same split, small red title tag at the top, captions on the seam with the word
                 being spoken in yellow
  meme_box       black canvas, white text box above the stream (cut to 4:3, like the meme-format
                 references), white captions under the video

daily.json "styles": the rotation (default: all four). Split styles need a webcam overlay; when
none is found the clip falls back to meme_box.

The block is drawn with Pillow (rounded boxes, colour emoji if an emoji font is installed); if
Pillow is missing, the renderer falls back to a plain ASS box without emoji.
"""
from __future__ import annotations

import os
import re
from datetime import date
from pathlib import Path

STYLES: dict[str, dict] = {
    "seam_block": {  # v2 (your review): keep the white box, add captions -> 2 words at a time, spoken word green
        "layout": "split", "divider": True,
        "block": {"at": "seam", "font": "bold", "size": 54, "fg": "#000000", "bg": "#FFFFFF", "shadow": True},
        "tag": {"font": "bold", "size": 40, "fg": "#FFFFFF", "bg": "#E5243B"},
        "captions": {"mode": "karaoke", "font": "montserrat_xb", "size": 88, "at": "below_block",
                     "highlight": "#3DFF5A", "max_words": 2}},
    "seam_captions": {
        "layout": "split", "divider": True,
        "block": {"at": "seam", "font": "montserrat_black", "size": 48, "fg": "#FFFFFF", "bg": "#000000"},
        "captions": {"mode": "outline", "font": "montserrat_black", "size": 86, "at": "below_block"}},
    "karaoke": {
        "layout": "split", "divider": False,
        "block": {"at": "top_left", "font": "archivo", "size": 36, "fg": "#FFFFFF", "bg": "#E5243B", "upper": True,
                  "max_w": 760},
        "captions": {"mode": "karaoke", "font": "montserrat_xb", "size": 92, "at": "seam", "highlight": "#FFE600"}},
    "meme_box": {  # v2 (your review): captions under the video, so fast/mumbled speech (xQc) is readable
        "layout": "letterbox", "divider": False,
        "block": {"at": "above_video", "font": "bold", "size": 56, "fg": "#000000", "bg": "#FFFFFF", "shadow": True},
        "captions": {"mode": "outline", "font": "montserrat_black", "size": 92, "at": "below_video", "max_words": 3}},
    # 29 Nov: more caption looks used by the big clip pages (bold caps, 1-2 words, the spoken word in colour)
    "yellow_pop": {
        "layout": "letterbox", "divider": False,
        "block": {"at": "above_video", "font": "bold", "size": 56, "fg": "#000000", "bg": "#FFFFFF", "shadow": True},
        "captions": {"mode": "karaoke", "font": "montserrat_black", "size": 100, "at": "below_video",
                     "highlight": "#FFE600", "max_words": 2}},
    "cyan_pop": {
        "layout": "split", "divider": True,
        "block": {"at": "seam", "font": "montserrat_black", "size": 48, "fg": "#FFFFFF", "bg": "#000000"},
        "captions": {"mode": "karaoke", "font": "montserrat_xb", "size": 92, "at": "below_block",
                     "highlight": "#00E5FF", "max_words": 2}},
    "pink_pop": {
        "layout": "letterbox", "divider": False,
        "block": {"at": "above_video", "font": "montserrat_black", "size": 52, "fg": "#FFFFFF", "bg": "#000000"},
        "captions": {"mode": "karaoke", "font": "montserrat_xb", "size": 94, "at": "below_video",
                     "highlight": "#FF3FA4", "max_words": 3}},
}
DEFAULT_ROTATION = ["seam_block", "yellow_pop", "seam_captions", "cyan_pop", "karaoke", "pink_pop", "meme_box"]
ACCENT = {"twitch": "#9146FF", "kick": "#53FC18", "youtube": "#FF0033"}

ASSET_FONTS = Path(__file__).resolve().parent / "fonts"  # bundled, OFL (same look on every computer)
_WIN = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
_MAC = Path("/System/Library/Fonts/Supplemental")
_LIN = Path("/usr/share/fonts/truetype")
# kind -> (font family for ASS, font files for Pillow, first that exists wins)
FONTS = {
    "bold": ("Arial", [_WIN / "arialbd.ttf", _MAC / "Arial Bold.ttf", _LIN / "liberation/LiberationSans-Bold.ttf",
                       _LIN / "dejavu/DejaVuSans-Bold.ttf"]),
    "black": ("Arial Black", [_WIN / "ariblk.ttf", _MAC / "Arial Black.ttf", _LIN / "google-fonts/Poppins-Bold.ttf",
                              _LIN / "liberation/LiberationSans-Bold.ttf", _LIN / "dejavu/DejaVuSans-Bold.ttf"]),
    "heavy": ("Segoe UI Black", [_WIN / "seguibl.ttf", _WIN / "ariblk.ttf", _MAC / "Arial Black.ttf",
                                 _LIN / "google-fonts/Poppins-Bold.ttf", _LIN / "dejavu/DejaVuSans-Bold.ttf"]),
    "montserrat_black": ("Montserrat Black", [ASSET_FONTS / "Montserrat-Black.ttf", _WIN / "ariblk.ttf"]),
    "montserrat_xb": ("Montserrat ExtraBold", [ASSET_FONTS / "Montserrat-ExtraBold.ttf", _WIN / "ariblk.ttf"]),
    "archivo": ("Archivo Black", [ASSET_FONTS / "ArchivoBlack-Regular.ttf", _WIN / "ariblk.ttf"]),
}
EMOJI_FONTS = [_WIN / "seguiemj.ttf", Path("/System/Library/Fonts/Apple Color Emoji.ttc"),
               _LIN / "noto/NotoColorEmoji.ttf", Path("/usr/share/fonts/noto/NotoColorEmoji.ttf")]

# one emoji "cluster": flags, or a pictograph + optional variation selector / skin tone / ZWJ joins
EMOJI_RE = re.compile("(?:[\U0001F1E6-\U0001F1FF]{2}|[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF]"
                      "[\uFE0F\U0001F3FB-\U0001F3FF]*(?:\u200D[\U0001F000-\U0001FAFF\u2600-\u27BF][\uFE0F\U0001F3FB-\U0001F3FF]*)*)")
TYPE_EMOJI = {"funny": "😂😂", "funny_quote": "😂😂", "reaction": "👀", "fail": "💀", "big_loss": "💀", "cringe": "💀",
              "shock": "😳", "shocking": "😳", "rare_event": "😳", "rage": "😡", "hype": "🔥", "win": "🔥",
              "wholesome": "🥹", "sad": "😭"}


def pillow_ok() -> bool:
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


def get(name: str | None) -> dict | None:
    return STYLES.get(name) if name else None


def pick(index: int, names: list[str] | None = None, day: str | None = None) -> str:
    """Rotate through the styles so a day's clips don't all look the same; the start shifts daily."""
    names = [n for n in (names or DEFAULT_ROTATION) if n in STYLES] or DEFAULT_ROTATION
    shift = date.fromisoformat(day[:10]).toordinal() if day and re.match(r"\d{4}-\d{2}-\d{2}", day) else 0
    return names[(index + shift) % len(names)]


def font_family(kind: str) -> str:
    return FONTS.get(kind, FONTS["bold"])[0]


def font_file(kind: str) -> Path | None:
    for f in FONTS.get(kind, FONTS["bold"])[1] + FONTS["bold"][1]:
        if Path(f).exists():
            return Path(f)
    return None


def emoji_font() -> Path | None:
    return next((f for f in EMOJI_FONTS if f.exists()), None)


def strip_emoji(text: str) -> str:
    return re.sub(r"\s{2,}", " ", EMOJI_RE.sub("", text or "")).strip()


def tidy_punct(text: str) -> str:
    """'DID IT !!!!!!! BEATING' -> 'DID IT! BEATING': one ! or ? at most, stuck to the word (your call, 28 Nov)."""
    text = re.sub(r"\s*([!?])(?:\s*[!?])+", r"\1", text or "")
    return re.sub(r"\s+([!?])", r"\1", text)


def strip_end_emoji(text: str) -> str:
    """'... in GTA 6 😂😂' -> '... in GTA 6' (your call, Nov 2026: no emoji at the end of the box).
    Also caps '!!!!!!' at one '!' (tidy_punct)."""
    return tidy_punct(re.sub(rf"(?:\s*(?:{EMOJI_RE.pattern}|[\uFE0F\u200D]))+\s*$", "", text or "").strip())


def has_emoji(text: str) -> bool:
    return bool(EMOJI_RE.search(text or ""))


def names_streamer(streamer: str | None, text: str | None) -> bool:
    """Does the text already say who it is? ("Speed ..." names IShowSpeed, "Kai ..." names Kai Cenat)"""
    if not streamer or not text:
        return False
    tokens = [t for t in re.findall(r"[a-z0-9]+", streamer.lower()) if len(t) >= 3]
    joined = re.sub(r"[^a-z0-9]", "", streamer.lower())
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if (len(w) >= 3 and w in tokens) or (len(w) >= 4 and w in joined):
            return True
    return False


def context_line(streamer: str | None, title: str | None, quote: str | None = None,
                 moment_type: str | None = None, *, allow_quote: bool = False) -> tuple[str | None, str | None]:
    """Context block text without an LLM, in the references' shape: who + what, then emoji.
    From the best viewer clip title. A transcript quote is NOT used by default: in story games
    the loudest lines are often NPC dialogue, and putting an NPC's words in the streamer's mouth
    is worse than no clip. (None, None) when there's nothing trustworthy to say."""
    emoji = TYPE_EMOJI.get(moment_type or "", "👀")
    if title:
        text = title if (names_streamer(streamer, title) or not streamer) else f"{streamer}: {title}"
        first = re.match(r"[\w']+", text)
        if first and streamer and first.group().lower() == re.sub(r"[^a-z0-9]", "", streamer.lower()):
            text = streamer + text[first.end():]  # "xqc ..." -> "xQc ...": the name as the streamer writes it
        elif first and first.group().islower():
            text = text[:1].upper() + text[1:]
        return strip_end_emoji(text), "viewer clip title"
    q = (quote or "").strip().strip('"').strip()
    if allow_quote and streamer and q and len(q.split()) >= 4 and len(q) <= 90:
        return f'{streamer}: "{q}"', "quote"
    return None, None


def accent(stream_platform: str | None) -> str:
    return ACCENT.get((stream_platform or "").lower(), "#FFFFFF")


def ass_colour(hex_rgb: str, alpha: int = 0) -> str:
    """#RRGGBB -> ASS &HAABBGGRR"""
    h = hex_rgb.lstrip("#")
    return f"&H{alpha:02X}{h[4:6]}{h[2:4]}{h[0:2]}".upper()


# ------------------------------------------------------------------ the block (Pillow)
def _runs(text: str) -> list[tuple[bool, str]]:
    out, pos = [], 0
    for m in EMOJI_RE.finditer(text):
        if m.start() > pos:
            out.append((False, text[pos:m.start()]))
        out.append((True, m.group()))
        pos = m.end()
    if pos < len(text):
        out.append((False, text[pos:]))
    return out


class _Painter:
    """Text + colour emoji with Pillow. Emoji fonts with fixed bitmap sizes (Noto Color Emoji) are
    drawn at their native size and scaled; scalable ones (Segoe UI Emoji) are drawn directly."""

    def __init__(self, kind: str, size: int):
        from PIL import ImageFont
        f = font_file(kind)
        self.font = ImageFont.truetype(str(f), size) if f else ImageFont.load_default(size)
        self.size, self.emoji, self.emoji_native = size, None, None
        ef = emoji_font()
        if ef:
            try:
                self.emoji = ImageFont.truetype(str(ef), size)
            except OSError:  # bitmap-only emoji font: one strike (109 px for Noto)
                try:
                    self.emoji_native = ImageFont.truetype(str(ef), 109)
                except OSError:
                    pass

    @property
    def can_emoji(self) -> bool:
        return bool(self.emoji or self.emoji_native)

    def emoji_w(self) -> int:
        return int(self.size * 1.18)

    def width(self, text: str) -> float:
        w = 0.0
        for is_e, run in _runs(text):
            w += self.emoji_w() * len(EMOJI_RE.findall(run)) if is_e else self.font.getlength(run)
        return w

    def draw(self, img, xy: tuple[float, float], text: str, fill: str) -> None:
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(img)
        x, y = xy
        for is_e, run in _runs(text):
            if not is_e:
                d.text((x, y), run, font=self.font, fill=fill)
                x += self.font.getlength(run)
                continue
            for e in EMOJI_RE.findall(run):
                ew = self.emoji_w()
                if self.emoji is not None:
                    d.text((x, y), e, font=self.emoji, embedded_color=True)
                elif self.emoji_native is not None:
                    g = Image.new("RGBA", (140, 140), (0, 0, 0, 0))
                    ImageDraw.Draw(g).text((0, 0), e, font=self.emoji_native, embedded_color=True)
                    box = g.getbbox()
                    if box:
                        g = g.crop(box).resize((int(self.size * 1.05), int(self.size * 1.05)))
                        asc = self.font.getmetrics()[0]
                        img.alpha_composite(g, (int(x + (ew - g.width) / 2), int(y + asc - g.height * 0.9)))
                x += ew


def _wrap(p: _Painter, text: str, max_w: float) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and p.width(trial) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    # don't leave a lone word (or lone emoji) on the last line when it can share the line above
    if len(lines) >= 2 and len(lines[-1].split()) == 1 and p.width(lines[-2] + " " + lines[-1]) <= max_w * 1.08:
        lines[-2:] = [lines[-2] + " " + lines[-1]]
    return lines


def _boxes(text: str, spec: dict, max_w: int) -> tuple:
    p = _Painter(spec.get("font", "bold"), int(spec.get("size", 50)))
    if not p.can_emoji:
        text = strip_emoji(text)
    if spec.get("upper"):
        text = text.upper()
    pad_x, pad_y = int(p.size * 0.42), int(p.size * 0.2)
    lines = _wrap(p, text, max_w - 2 * pad_x)
    asc, desc = p.font.getmetrics()
    line_h = asc + desc + 2 * pad_y
    widths = [int(p.width(ln)) + 2 * pad_x for ln in lines]
    return p, lines, widths, line_h, pad_x, pad_y


def block_png(text: str, out: Path, spec: dict, *, tag: str | None = None, tag_spec: dict | None = None,
              max_w: int = 940, align: str = "center") -> tuple[int, int] | None:
    """Render the context block (+ optional quote tag above it) to a transparent PNG.
    Returns (width, height), or None when Pillow isn't installed (caller falls back to ASS)."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    max_w = int(spec.get("max_w", max_w))
    parts = []
    if tag and tag_spec:
        parts.append((tag, tag_spec))
    parts.append((text, spec))
    laid = [(_boxes(t, s, max_w), s) for t, s in parts]
    gap = 14
    total_w = max(max(w) for (_, _, w, *_), _ in laid)
    total_h = sum(len(lines) * lh for (_, lines, _, lh, *_), _ in laid) + gap * (len(laid) - 1)
    m = 18 if spec.get("shadow") else 0  # margin for the shadow; the caller offsets by -m
    img = Image.new("RGBA", (total_w + 2 * m, total_h + 2 * m), (0, 0, 0, 0))
    boxes = []
    y = m
    for (p, lines, widths, lh, pad_x, pad_y), s in laid:
        r = int(min(lh * 0.32, 24))
        for ln, w in zip(lines, widths):
            x = m + (0 if align == "left" else (total_w - w) // 2)
            boxes.append(([x, y, x + w, y + lh + 1], r, s, p, ln, pad_x, pad_y))
            y += lh
        y += gap
    if m:  # soft dark shadow under the boxes so white stays readable on bright game skies
        from PIL import ImageFilter
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        for (x0, y0, x1, y1), r, *_ in boxes:
            sd.rounded_rectangle([x0, y0 + 4, x1, y1 + 4], radius=r, fill=(0, 0, 0, 150))
        img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(7)))
    d = ImageDraw.Draw(img)
    for rect, r, s, p, ln, pad_x, pad_y in boxes:
        d.rounded_rectangle(rect, radius=r, fill=s.get("bg", "#FFFFFF"))
        p.draw(img, (rect[0] + pad_x, rect[1] + pad_y), ln, s.get("fg", "#000000"))
    img.save(out)
    return total_w + 2 * m, total_h + 2 * m


def emoji_png(emoji: str, out: Path, size: int) -> Path | None:
    """A big emoji as a sticker (the meme fallback: original, always safe to post)."""
    try:
        from PIL import Image
    except ImportError:
        return None
    p = _Painter("bold", max(40, size // 2))
    if not p.can_emoji:
        return None
    img = Image.new("RGBA", (int(p.size * 1.6), int(p.size * 1.6)), (0, 0, 0, 0))
    p.draw(img, (int(p.size * 0.2), int(p.size * 0.15)), emoji[:2], "#FFFFFF")
    box = img.getbbox()
    if not box:
        return None
    img.crop(box).resize((size, size)).save(out)
    return out


def estimate_block_h(text: str, spec: dict, max_w: int = 940) -> int:
    """Block height without Pillow (ASS fallback): chars per line from the font size."""
    size = int(spec.get("size", 50))
    per_line = max(8, int((int(spec.get("max_w", max_w)) - size) / (size * 0.56)))
    n = max(1, -(-len(strip_emoji(text)) // per_line))
    return n * int(size * 1.55)


def ass_wrap(text: str, spec: dict, max_w: int = 940) -> str:
    """Manual line breaks for the ASS fallback (libass boxes each line)."""
    size = int(spec.get("size", 50))
    per_line = max(8, int((int(spec.get("max_w", max_w)) - size) / (size * 0.56)))
    lines, cur = [], ""
    for w in strip_emoji(text).split():
        if cur and len(cur) + 1 + len(w) > per_line:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return "\\N".join(lines)
