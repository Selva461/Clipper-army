"""Adds the "Make videos" page to the v2 dashboard, or takes it out again.

    python install_make_page.py C:\\clipper-army\\v2           add it
    python install_make_page.py C:\\clipper-army\\v2 --undo    put back the files as they were

It copies dashboard\\make_page.py and dashboard\\make.html, and adds 5 lines to dashboard\\server.py and one link to
dashboard\\index.html. server.py and index.html are first kept as <name>.before-make-page, and nothing else is touched.
Running it twice changes nothing the second time. Works with the 25 Dec and the 26 Dec server.py.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MARK = "make_page"
KEEP = ".before-make-page"

IMPORT_AT = "import read  # noqa: E402\n"
IMPORT = "import make_page  # noqa: E402  (the Make videos page, 27 Dec)\n"
GET_AT = '            path, _, q = self.path.partition("?")\n'
GET = "            if make_page.get(self, path, q, TOKEN):  # /make, its pictures and its state\n                return\n"
POST_AT = "        def do_POST(self):\n"
POST = "            if make_page.post(self, TOKEN):  # the Make videos page's buttons\n                return\n"
LINK = ('<a href="/make" id="make-videos-link" style="position:fixed;right:18px;bottom:18px;z-index:99;background:#8a1a12;'
        'color:#fff;font:700 16px system-ui,sans-serif;padding:12px 18px;border-radius:10px;text-decoration:none;'
        'box-shadow:0 4px 14px #0004">Make videos</a>\n')


def keep(f: Path) -> None:
    """Called only on a file that doesn't have the page yet, so it is the right one to put back (also after the
    26 Dec fixes replaced server.py and the installer is run again)."""
    shutil.copy2(f, f.with_name(f.name + KEEP))


def read(f: Path) -> tuple[str, str]:
    """(text, line ending): Windows files keep their CRLF line endings."""
    s = f.read_bytes().decode("utf-8")
    return s, "\r\n" if "\r\n" in s else "\n"


def patch_server(f: Path) -> str:
    s, nl = read(f)
    if MARK in s:
        return "server.py already has the page"
    ends = lambda t: t.replace("\n", nl)
    for at in (IMPORT_AT, GET_AT, POST_AT):
        if s.count(ends(at)) != 1:
            raise SystemExit(f"server.py doesn't look like the one this was made for (looked for {at.strip()!r}). Nothing was changed.")
    keep(f)
    for at, add in ((IMPORT_AT, IMPORT), (GET_AT, GET), (POST_AT, POST)):
        s = s.replace(ends(at), ends(at + add))
    f.write_bytes(s.encode("utf-8"))
    return "server.py: 5 lines added"


def patch_index(f: Path) -> str:
    if not f.exists():
        return "index.html not found: open http://127.0.0.1:8765/make directly"
    s, nl = read(f)
    if "make-videos-link" in s:
        return "index.html already has the link"
    keep(f)
    i = s.lower().rfind("</body>")
    link = LINK.replace("\n", nl)
    s = s[:i] + link + s[i:] if i >= 0 else s + link
    f.write_bytes(s.encode("utf-8"))
    return "index.html: Make videos button added (bottom right)"


def install(v2: Path) -> None:
    dash = v2 / "dashboard"
    if not (dash / "server.py").exists():
        raise SystemExit(f"No dashboard\\server.py in {v2}. Give the v2 folder, e.g. C:\\clipper-army\\v2")
    lines = [patch_server(dash / "server.py")]
    for name in ("make_page.py", "make.html"):          # the page's own files: copied over an older copy, removed by --undo
        shutil.copy2(HERE / "dashboard" / name, dash / name)
        lines.append(f"{name}: copied")
    lines.append(patch_index(dash / "index.html"))
    print("\n".join(lines))
    print("Done. Restart the dashboard (close it in Task Manager, then start it as usual) and press Make videos.")


def undo(v2: Path) -> None:
    dash = v2 / "dashboard"
    for name in ("server.py", "index.html", "make_page.py", "make.html"):
        f, k = dash / name, dash / (name + KEEP)
        if name.startswith("make"):
            if f.exists():
                f.unlink()
                print(f"{name}: removed")
        elif k.exists():
            shutil.move(k, f)
            print(f"{name}: put back")
    print("Done. Restart the dashboard.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    (undo if "--undo" in sys.argv else install)(Path(sys.argv[1]))
