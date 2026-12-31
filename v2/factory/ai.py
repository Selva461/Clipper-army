"""Free-tier AI calls with a budget that survives between runs.

Root cause of the old 429 storms: each run started with no memory of what the previous run had used, so it learned
the limits again by hitting them (in-memory "spent" sets, fixed 65 s sleeps, 30-minute rests). Here every call is
written to the ledger, each provider's limits are known up front, and a call is only sent when the provider has
room. When no provider has room soon, `BudgetSpent` says when one will, and the writing stage simply stops until
a later tick. Rendering and posting never call the AI, so they never wait on it.
"""
from __future__ import annotations

import math
import re
import sys
import time
from datetime import datetime, timedelta, timezone

from .ledger import Ledger

MAX_WAIT_S = 90  # wait in-line only for a per-minute window; anything longer goes to a later tick
BROKEN_REST_S = 15 * 60  # a provider whose call failed for another reason (bad model name, bad key, outage)
MINUTE_HITS = 3          # per-minute refusals in one ask before that provider is left alone (another app shares the key)


class BudgetSpent(RuntimeError):
    def __init__(self, retry_at: float, why: str):
        super().__init__(f"no AI provider has room until {datetime.fromtimestamp(retry_at, timezone.utc):%H:%M} UTC: {why}")
        self.retry_at = retry_at


def tokens(*texts: str) -> int:
    return sum(len(t or "") for t in texts) // 4 + 1  # ~4 characters per token


def limit_kind(err: str) -> str | None:
    """'day' for a spent daily quota, 'minute' for a per-minute limit, None for other errors."""
    low = err.lower()
    if not ("429" in low or "quota" in low or "rate limit" in low):
        return None
    flat = low.replace(" ", "")
    return "day" if any(k in flat for k in ("perday", "(rpd)", "(tpd)", "daily")) else "minute"


def next_reset(now: float, rule: str) -> float:
    """'HH:MMZ' = the provider's daily reset time in UTC (Gemini: midnight Pacific = 08:00Z in winter)."""
    hh, mm = (int(x) for x in rule.rstrip("Z").split(":"))
    t = datetime.fromtimestamp(now, timezone.utc).replace(hour=hh, minute=mm, second=0, microsecond=0)
    return (t if t.timestamp() > now else t + timedelta(days=1)).timestamp()


def default_call(provider: str, system: str, prompt: str, max_tokens: int) -> tuple[str, str | None, int | None]:
    """The old app's raw provider call. Returns (text, finish reason, tokens used if the provider said)."""
    from clipper import llm as L
    gem = provider == "gemini"  # Gemini's thinking counts toward its cap: give it 3x and think "low" (17 Dec)
    out = L._call(provider, system, [{"type": "text", "text": prompt}], max_tokens * 3 if gem else max_tokens, None,
                  thinking="low" if gem else None, retries=0)  # 0: a hidden retry on 429 spends quota twice
    info = dict(L.LAST)
    sent = sum(int(info.get(k) or 0) for k in ("out_tokens", "thought_tokens"))
    return out, info.get("finish"), (tokens(system, prompt) + sent) if sent else None


class AI:
    def __init__(self, ledger: Ledger, limits: dict[str, dict], order: list[str], *, call=default_call,
                 clock=time.time, sleep=time.sleep):
        self.l, self.limits, self.order, self.call, self.clock, self.sleep = ledger, limits, order, call, clock, sleep

    def _used(self, p: str, window: float) -> tuple[int, int, float | None]:
        r = self.l.q("SELECT COUNT(*) n, COALESCE(SUM(tokens),0) t, MIN(ts) first FROM ai_calls "
                     "WHERE provider=? AND ts>?", p, self.clock() - window)[0]
        return r["n"], r["t"], r["first"]

    def room_at(self, p: str, need: int) -> float:
        """The earliest time provider p can take a call of `need` tokens (now if it can)."""
        t, lim = self.clock(), self.limits.get(p, {})
        cd = self.l.q("SELECT until FROM cooldowns WHERE key=?", f"ai:{p}")
        at = max(t, cd[0]["until"]) if cd else t
        for window, rk, tk in ((60, "rpm", "tpm"), (86400, "rpd", "tpd")):
            n, used, first = self._used(p, window)
            if (rk in lim and n + 1 > lim[rk]) or (tk in lim and used + need > lim[tk]):
                at = max(at, (first or t) + window)
        return at

    def _record(self, p: str, n: int, outcome: str) -> None:
        self.l.db.execute("INSERT INTO ai_calls VALUES (?,?,?,?)", (self.clock(), p, n, outcome))

    def ask(self, prompt: str, max_tokens: int, system: str = "") -> str:
        """One reply. Each provider is tried while it has room; one that keeps failing is left out of this ask, so
        a bad model name or a dead key ends the ask (BudgetSpent) instead of retrying every minute for hours while
        the tick holds its lease and no other tick can post."""
        need = tokens(system, prompt) + max_tokens
        errors: list[str] = []
        cut: set[str] = set()     # providers that cut this reply off: a retry would cut it again
        broken: set[str] = set()  # providers that failed or kept refusing in this ask
        minute_hits: dict[str, int] = {}
        while True:
            left = [p for p in self.order if p not in cut | broken]
            if not left:
                if broken:
                    raise BudgetSpent(min(self.room_at(p, need) for p in broken), "; ".join(errors[-3:]))
                raise RuntimeError("every provider cut its reply off: " + "; ".join(errors))
            free = {p: self.room_at(p, need) for p in left}
            ready = [p for p in free if free[p] <= self.clock()]
            if not ready:
                soonest = min(free.values())
                if soonest - self.clock() <= MAX_WAIT_S:
                    self.sleep(soonest - self.clock())
                    continue
                raise BudgetSpent(soonest, "; ".join(errors[-3:]) or "limits reached")
            p = ready[0]
            try:
                out, finish, used = self.call(p, system, prompt, max_tokens)
            except Exception as e:  # recorded below with its kind; the next provider is tried
                kind = limit_kind(str(e))
                self._record(p, need, f"limit_{kind}" if kind else "error")
                if kind == "day":
                    rule = self.limits.get(p, {}).get("day_reset")
                    until = next_reset(self.clock(), rule) if rule else self.clock() + 86400
                    self.l.cool(f"ai:{p}", until, str(e)[:300])
                    broken.add(p)
                elif kind == "minute":
                    self.l.cool(f"ai:{p}", self.clock() + 60, str(e)[:300])
                    minute_hits[p] = minute_hits.get(p, 0) + 1
                    if minute_hits[p] >= MINUTE_HITS:
                        broken.add(p)
                else:  # not a limit: it won't mend in a minute; shown on the dashboard until a call works
                    self.l.cool(f"ai:{p}", self.clock() + BROKEN_REST_S, str(e)[:300])
                    self.l.set_health(f"ai:{p}", False, f"call failed, resting {BROKEN_REST_S // 60} min: {str(e)[:300]}")
                    broken.add(p)
                errors.append(f"{p}: {str(e)[:200]}")
                print(f"  ai: {p} failed ({kind or 'error'}): {str(e)[:300]}", file=sys.stderr)
                continue
            self._record(p, used or need, "ok" if out.strip() else "empty")
            self.l.set_health(f"ai:{p}", True, "last call worked")
            if str(finish).upper() in ("MAX_TOKENS", "LENGTH") or not out.strip():
                errors.append(f"{p}: reply cut off or empty")
                cut.add(p)
                continue
            print(f"  ai: {p} ok, ~{used or need} tokens", file=sys.stderr)
            return out

def strip_markdown_title(text: str) -> str:
    """Free models wrap the title line in **bold**; the story checks rightly read that as a different line 1."""
    return re.sub(r"^\s*(?:#+\s*)?\*\*(.+?)\*\*\s*$", r"\1", text, flags=re.M)


def budget_report(ai: AI) -> dict[str, dict]:
    out = {}
    for p in ai.order:
        n_m, t_m, _ = ai._used(p, 60)
        n_d, t_d, _ = ai._used(p, 86400)
        out[p] = {"calls_24h": n_d, "tokens_24h": t_d, "calls_1m": n_m, "tokens_1m": t_m,
                  "limits": ai.limits.get(p, {}), "free_in_s": max(0, math.ceil(ai.room_at(p, 1000) - ai.clock()))}
    return out
