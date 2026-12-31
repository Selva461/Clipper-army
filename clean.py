import sys, os, hashlib, collections
from pathlib import Path
root = Path(sys.argv[1] if len(sys.argv) > 1 else r'C:\clipper-army'); back = root / 'backups'
def code(f):
    with open(f, 'rb') as h: return hashlib.file_digest(h, 'sha256').hexdigest()
def files(top):
    for d, subs, names in os.walk(top):
        subs[:] = [s for s in subs if not os.path.islink(os.path.join(d, s)) and not os.path.isjunction(os.path.join(d, s))]
        for n in names:
            f = Path(d, n)
            try: yield f, f.stat().st_size
            except OSError: pass
freed = n = 0
print('Deleting backup files that still exist, byte for byte, in the live folder ...', flush=True)
for f, size in list(files(back)):
    live = root / Path(*f.relative_to(back).parts[1:])
    try:
        if size < 1e6 or not live.is_file() or live.samefile(f) or live.stat().st_size != size or code(live) != code(f): continue
        f.unlink(); freed += size; n += 1
    except OSError as e: print('  skipped', f.name, e)
print(f'FREED {freed / 1e9:.2f} GB, {n} exact copies')
tree, kinds, total = collections.Counter(), collections.Counter(), 0
for f, size in files(root):
    p = f.relative_to(root).parts[:-1]; total += size; kinds[f.suffix.lower() or '(none)'] += size
    for i in range(1, min(len(p), 5) + 1): tree[p[:i]] += size
print(f'\nLEFT {total / 1e9:.1f} GB. Biggest folders:')
for p in sorted(k for k in tree if tree[k] > 4e8): print(f"{tree[p] / 1e9:7.2f} GB  {'  ' * (len(p) - 1)}{p[-1]}")
print('\nBy type: ' + ', '.join(f'{k} {v / 1e9:.1f}' for k, v in kinds.most_common(10)))
