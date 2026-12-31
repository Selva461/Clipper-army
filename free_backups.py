import sys, hashlib
from pathlib import Path
root = Path(sys.argv[1] if len(sys.argv) > 1 else r'C:\clipper-army'); back = root / 'backups'
def code(f):
    with open(f, 'rb') as h: return hashlib.file_digest(h, 'sha256').hexdigest()
freed, n, kept = 0, 0, 0
for f in list(back.rglob('*')):
    if f.suffix.lower() not in {'.mp4', '.mov', '.mkv', '.webm'} or not f.is_file(): continue
    live = root / Path(*f.relative_to(back).parts[1:])
    size = f.stat().st_size
    if not live.is_file() or live.samefile(f) or live.stat().st_size != size or code(live) != code(f): kept += size; continue
    f.unlink(); freed += size; n += 1
    print('deleted', f.relative_to(back), flush=True)
print(f'FREED {freed / 1e9:.2f} GB, {n} exact copies. Kept {kept / 1e9:.2f} GB of backup videos that have no exact twin.')
