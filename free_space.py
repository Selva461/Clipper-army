import sys, json, sqlite3, collections
from datetime import datetime, timezone
from pathlib import Path
root = Path(sys.argv[2] if len(sys.argv) > 2 else r'C:\clipper-army'); work = (root / 'v2' / 'work').resolve()
go = len(sys.argv) > 1 and sys.argv[1] == 'delete'
ext = {'.mp4', '.mov', '.mkv', '.webm'}
db = sqlite3.connect((root / 'v2' / 'data' / 'ledger.db').resolve().as_uri() + '?mode=ro', uri=True)
posts = collections.defaultdict(dict)
for vid, plat, state in db.execute('SELECT video_id, platform, state FROM posts'): posts[vid][plat] = state
known = {r[0] for r in db.execute('SELECT id FROM videos')}
db.close()
vids = lambda d: [f for f in d.rglob('*') if f.suffix.lower() in ext and f.is_file() and f.resolve().is_relative_to(work)]
now = datetime.now(timezone.utc)
def live(folder, vid):
    if vid in known:
        p = posts[vid]
        ok = ('published',) if p.get('drive') != 'published' else ('published', 'failed')
        return p.get('youtube') == 'published' and all(p.get(x) in ok for x in ('instagram', 'facebook'))
    return False
pick, kept = collections.defaultdict(list), 0
for m in work.rglob('meta.json'):
    vid = m.parent.relative_to(work).as_posix()
    if vid.startswith('clips/'): continue
    if live(m.parent, vid): pick['posted: ' + vid.split('/')[0]] += [f for f in m.parent.iterdir() if f.suffix.lower() in ext and f.is_file()]
    elif (m.parent / 'final.mp4').exists(): kept += 1
if (work / 'clips').exists(): pick['streamer clips'] = vids(work / 'clips')
gb = lambda fs: sum(f.stat().st_size for f in fs) / 1e9
total, bad = 0, 0
for k in sorted(pick):
    fs = sorted(set(pick[k]))
    if not fs: continue
    size = gb(fs)
    if go:
        for f in fs:
            try: f.unlink()
            except OSError as e: bad += 1; print('  could not delete', f, e)
    total += size
    print(f"{'DELETED' if go else 'would delete'}  {k}: {len(fs)} files, {size:.2f} GB")
print(f"{'FREED' if go else 'TOTAL'} {total:.2f} GB" + (f', {bad} files not deleted' if bad else ''))
print(f'kept: {kept} videos not posted on YouTube, Instagram and Facebook yet')
if not go:
    chosen = {f for fs in pick.values() for f in fs}
    left = collections.Counter()
    for f in root.rglob('*'):
        if f.suffix.lower() in ext and f not in chosen and f.is_file():
            left['\\'.join(f.relative_to(root).parts[:-1][:4])] += f.stat().st_size
    print('other videos on the laptop, not touched:')
    for k, n in left.most_common(15): print(f'  {n / 1e9:6.2f} GB  {k}')
