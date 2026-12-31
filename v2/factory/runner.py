"""One tick: run every stage once, in order. Safe to start at any time and as often as wanted: a lease stops two
ticks overlapping, and every stage continues from what the ledger says."""
from __future__ import annotations

import sqlite3
import threading
import time
import traceback

from . import stages
from .ledger import Ledger

ORDER = [("import", stages.import_videos), ("check", stages.check), ("youtube", stages.youtube),
         ("cloud", stages.cloud), ("instagram", stages.instagram), ("facebook", stages.facebook), ("archive", stages.archive),
         ("write", stages.write), ("render", stages.render),
         ("import2", stages.import_videos), ("check2", stages.check), ("collect", stages.collect),
         ("health", stages.health)]
# A running tick renews its lease every BEAT_S, so the lease itself can be short: after a crash or a reboot mid-tick
# (when Windows may hand the dead tick's process number to another program, so alive() can't tell) the next tick
# waits at most LEASE_S instead of the old 3 hours (26 Dec).
LEASE_S = 30 * 60
BEAT_S = 5 * 60


def _heartbeat(path, name: str, owner: str, stop: threading.Event) -> None:
    """Keep the lease ours while the tick runs, on its own database connection (sqlite connections stay in the
    thread that made them). Before this, a tick that ran past LEASE_S (a hand-started one: only the scheduled task
    has a 3-hour stop) let the next tick start beside it, and both posted from the same queue (26 Dec)."""
    db = sqlite3.connect(path, timeout=30, isolation_level=None)
    try:
        while not stop.wait(BEAT_S):
            try:
                db.execute("UPDATE leases SET until=? WHERE name=? AND owner=?", (time.time() + LEASE_S, name, owner))
            except sqlite3.OperationalError:  # the database was busy for 30 s: the next beat tries again
                pass
    finally:
        db.close()


def tick(l: Ledger, cfg: dict, deps: stages.Deps, only: set[str] | None = None) -> dict:
    """Posting runs before writing/rendering, so a slow AI day never delays what is already made.
    A failing stage is recorded (events + health 'stage:<name>') and the rest still run."""
    if not l.lease("tick", LEASE_S):
        deps.log("  another tick is running; this one stops")
        return {"skipped": True}
    out: dict = {}
    stop = threading.Event()
    owner = getattr(l, "_leases", {}).get("tick")
    if owner:
        threading.Thread(target=_heartbeat, args=(l.path, "tick", owner, stop), daemon=True).start()
    try:
        for name, fn in ORDER:
            if only and name.rstrip("23") not in only:
                continue
            t0 = time.time()
            try:
                out[name] = fn(l, cfg, deps)
                l.set_health(f"stage:{name.rstrip('23')}", True, f"{out[name]} in {time.time() - t0:.0f} s")
            except Exception as e:  # recorded and shown on the dashboard; the next stages still run
                out[name] = f"error: {e}"
                l.set_health(f"stage:{name.rstrip('23')}", False, f"{type(e).__name__}: {e}")
                l.event("stage:error", traceback.format_exc()[-1800:])
                deps.log(f"  stage {name} failed: {type(e).__name__}: {e}")
        l.set_health("tick", True, " | ".join(f"{k}={v}" for k, v in out.items()))
    finally:
        stop.set()
        l.unlock("tick")
    return out
