"""One tick: run every stage once, in order. Safe to start at any time and as often as wanted: a lease stops two
ticks overlapping, and every stage continues from what the ledger says."""
from __future__ import annotations

import time
import traceback

from . import stages
from .ledger import Ledger

ORDER = [("import", stages.import_videos), ("check", stages.check), ("youtube", stages.youtube),
         ("instagram", stages.instagram), ("write", stages.write), ("render", stages.render),
         ("import2", stages.import_videos), ("check2", stages.check), ("collect", stages.collect),
         ("health", stages.health)]
LEASE_S = 3 * 3600  # a tick that dies leaves the lease; after this the next tick may run


def tick(l: Ledger, cfg: dict, deps: stages.Deps, only: set[str] | None = None) -> dict:
    """Posting runs before writing/rendering, so a slow AI day never delays what is already made.
    A failing stage is recorded (events + health 'stage:<name>') and the rest still run."""
    if not l.lease("tick", LEASE_S):
        deps.log("  another tick is running; this one stops")
        return {"skipped": True}
    out: dict = {}
    try:
        for name, fn in ORDER:
            if only and name.rstrip("2") not in only:
                continue
            t0 = time.time()
            try:
                out[name] = fn(l, cfg, deps)
                l.set_health(f"stage:{name.rstrip('2')}", True, f"{out[name]} in {time.time() - t0:.0f} s")
            except Exception as e:  # recorded and shown on the dashboard; the next stages still run
                out[name] = f"error: {e}"
                l.set_health(f"stage:{name.rstrip('2')}", False, f"{type(e).__name__}: {e}")
                l.event("stage:error", traceback.format_exc()[-1800:])
                deps.log(f"  stage {name} failed: {type(e).__name__}: {e}")
        l.set_health("tick", True, " | ".join(f"{k}={v}" for k, v in out.items()))
    finally:
        l.unlock("tick")
    return out
