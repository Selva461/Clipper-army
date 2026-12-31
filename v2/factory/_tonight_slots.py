"""31 Dec 2026: extra Instagram times for Emperors at War tonight only (Avles: "post many today"). "on" adds them, "off" puts the normal six back."""
import sys
from pathlib import Path
F = Path(__file__).with_name("channels.json")
NORMAL = ["23:00", "01:00", "03:00", "05:00", "13:00", "18:00"]
TONIGHT = ["13:00", "14:30", "16:00", "17:00", "18:00", "19:30", "21:00", "22:30", "00:00", "01:30", "03:00", "05:00"]


def text(slots):
    return '"slots_utc": [\r\n' + ",\r\n".join(f'          "{s}"' for s in slots) + "\r\n        ]"


old, new = (NORMAL, TONIGHT) if sys.argv[1] == "on" else (TONIGHT, NORMAL)
raw = F.read_bytes().decode("utf-8")
nl = "\r\n" if "\r\n" in raw else "\n"
a, b = text(old).replace("\r\n", nl), text(new).replace("\r\n", nl)
if raw.count(a) == 1:
    part = F.with_suffix(".part")
    part.write_bytes(raw.replace(a, b).encode("utf-8"))
    part.replace(F)
    print("Instagram times now:", new)
else:
    print("nothing to change")
    sys.exit(0 if raw.count(b) == 1 else 1)
