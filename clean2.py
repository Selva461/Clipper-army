import sys, os
from pathlib import Path
root = Path(sys.argv[1] if len(sys.argv) > 1 else r'C:\clipper-army'); work = root / 'v2' / 'work'
vid = {'.mp4', '.mov', '.mkv', '.webm'}
def files(top, ext):
    for d, subs, names in os.walk(top):
        subs[:] = [s for s in subs if not os.path.islink(os.path.join(d, s)) and not os.path.isjunction(os.path.join(d, s))]
        for n in names:
            if Path(n).suffix.lower() in ext: yield Path(d, n)
jobs = {'old streamer clips (posts)': list(files(root / 'posts', vid)),
        'old versions in backups': list(files(root / 'backups', vid)),
        'imported Emperors batches': list(files(work / 'emperors' / 'inbox', vid | {'.zip'})) + list(files(work / 'emperors' / 'unzipped', vid | {'.zip'})),
        'test renders (_trial)': [f for d in work.glob('_trial_*') for f in files(d, vid)]}
total = 0
for name, fs in jobs.items():
    freed = 0
    for f in fs:
        try: size = f.stat().st_size; f.unlink(); freed += size
        except OSError as e: print('  skipped', f, e)
    total += freed; print(f'{freed / 1e9:6.2f} GB  {name}: {len(fs)} files', flush=True)
print(f'FREED {total / 1e9:.2f} GB')
