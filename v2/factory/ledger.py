"""The ledger: the one record of every video, post, AI call and health check (SQLite, standard library).

Videos and posts move through fixed states. A move is allowed only from the states listed in MOVES, and it is
written with `WHERE state = <the state we read>`, so two runs can never move the same row twice.
"""
from __future__ import annotations

import json
import os
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS videos (
  id TEXT PRIMARY KEY,            -- folder path under v2/work, e.g. stories_v3/012
  channel TEXT NOT NULL,
  folder TEXT NOT NULL,
  title TEXT NOT NULL,
  description TEXT NOT NULL DEFAULT '',
  kind TEXT NOT NULL DEFAULT '',
  lane INTEGER NOT NULL DEFAULT 0,   -- posting order between folders (channels.json order), then by id
  seconds REAL,
  genes TEXT NOT NULL DEFAULT '{}',
  state TEXT NOT NULL,            -- new | ready | held | retired
  reason TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS one_title_per_channel ON videos(channel, title) WHERE state != 'retired';
CREATE TABLE IF NOT EXISTS posts (
  video_id TEXT NOT NULL REFERENCES videos(id),
  platform TEXT NOT NULL,         -- youtube | instagram
  state TEXT NOT NULL,            -- see MOVES
  remote_id TEXT NOT NULL DEFAULT '',
  container_id TEXT NOT NULL DEFAULT '',
  url TEXT NOT NULL DEFAULT '',
  publish_at TEXT NOT NULL DEFAULT '',
  attempts INTEGER NOT NULL DEFAULT 0,
  next_try_at TEXT NOT NULL DEFAULT '',
  last_error TEXT NOT NULL DEFAULT '',
  started_at TEXT NOT NULL DEFAULT '',
  updated_at TEXT NOT NULL,
  PRIMARY KEY (video_id, platform)
);
CREATE TABLE IF NOT EXISTS metrics (
  video_id TEXT NOT NULL, platform TEXT NOT NULL, age TEXT NOT NULL,   -- 24h | 72h | 7d
  data TEXT NOT NULL, retention TEXT NOT NULL DEFAULT '[]', taken_at TEXT NOT NULL,
  PRIMARY KEY (video_id, platform, age)
);
CREATE TABLE IF NOT EXISTS ai_calls (
  ts REAL NOT NULL, provider TEXT NOT NULL, tokens INTEGER NOT NULL, outcome TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ai_calls_by_time ON ai_calls(provider, ts);
CREATE TABLE IF NOT EXISTS cooldowns (key TEXT PRIMARY KEY, until REAL NOT NULL, reason TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS health (key TEXT PRIMARY KEY, ok INTEGER NOT NULL, detail TEXT NOT NULL, checked_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events (ts TEXT NOT NULL, video_id TEXT, platform TEXT, kind TEXT NOT NULL, detail TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS events_by_video ON events(video_id, kind);
CREATE TABLE IF NOT EXISTS leases (name TEXT PRIMARY KEY, owner TEXT NOT NULL, until REAL NOT NULL);
"""

# post state -> states it may move to
MOVES = {
    "uploading": {"scheduled", "failed"},  # or released (row deleted) when YouTube is known not to have it
    "scheduled": {"published"},
    "container": {"processing", "retry", "failed"},                 # Instagram: container made, file not sent
    "processing": {"publishing", "retry", "failed"},                # file sent, Meta is processing it
    "publishing": {"published", "scheduled", "failed", "retry"},     # retry: Facebook refused the Reel's length at finish (nothing posted)
    "cloud": {"published", "failed"},                               # Instagram: handed to the cloud script (cloud.py)  # scheduled: a Facebook Reel with a future time
    "retry": {"container", "failed"},                               # Meta said ERROR: nothing posted, new container
    "published": set(),
    "failed": set(),
}
VIDEO_MOVES = {"new": {"ready", "held", "retired"}, "held": {"ready", "retired"}, "ready": {"held", "retired"},
               "retired": set()}


def alive(pid: int) -> bool:
    """Is this process still running? (os.kill(pid, 0) would END the process on Windows, so ask the kernel.)"""
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
        if not h:
            return False
        try:
            return k.WaitForSingleObject(h, 0) == 0x102  # WAIT_TIMEOUT: not finished
        finally:
            k.CloseHandle(h)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def now() -> datetime:
    return datetime.now(timezone.utc)


def iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(s: str) -> datetime | None:
    """ISO time from the ledger or a platform (2026-12-18T23:00:00Z, .000Z or +00:00), as UTC; '' -> None."""
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc) if s else None


class StaleMove(RuntimeError):
    """The row was not in the state this run read: another run moved it first. Nothing was changed."""


class Ledger:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(SCHEMA)
        self._leases: dict[str, str] = {}  # name -> the owner string this object wrote (see lease/unlock)
        cols = {r[1] for r in self.db.execute("PRAGMA table_info(videos)")}
        if "winner" not in cols:  # runbook R14A (21 Dec): proven winners and their re-runs
            self.db.execute("ALTER TABLE videos ADD COLUMN winner INTEGER NOT NULL DEFAULT 0")
            self.db.execute("ALTER TABLE videos ADD COLUMN rerun_of TEXT NOT NULL DEFAULT ''")

    def close(self) -> None:
        self.db.close()

    @contextmanager
    def tx(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield self.db
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        self.db.execute("COMMIT")

    def q(self, sql: str, *args) -> list[sqlite3.Row]:
        return self.db.execute(sql, args).fetchall()

    def event(self, kind: str, detail: str, video_id: str | None = None, platform: str | None = None) -> None:
        self.db.execute("INSERT INTO events VALUES (?,?,?,?,?)", (iso(now()), video_id, platform, kind, detail[:2000]))

    # ------------------------------------------------------------------ videos
    def add_video(self, *, id: str, channel: str, folder: str, title: str, description: str = "", kind: str = "",
                  lane: int = 0, seconds: float | None = None, genes: dict | None = None, state: str = "new",
                  reason: str = "") -> None:
        """Insert a new video. A second video with the same title on the same channel is refused by the
        one_title_per_channel index (sqlite3.IntegrityError): the caller retires it instead."""
        t = iso(now())
        self.db.execute("INSERT INTO videos (id, channel, folder, title, description, kind, lane, seconds, genes, state, reason, "
                        "created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (id, channel, folder, title, description, kind, lane, seconds, json.dumps(genes or {}), state,
                         reason, t, t))
        self.event(f"video:{state}", reason or folder, id)

    def retitle(self, vid: str, title: str, description: str) -> bool:
        """New title/description from meta.json for a video nothing has posted yet; False once any post exists
        (a posted title is changed on the platform, never here). Same-title clash: sqlite3.IntegrityError."""
        cur = self.db.execute("UPDATE videos SET title=?, description=?, updated_at=? WHERE id=? AND NOT EXISTS "
                              "(SELECT 1 FROM posts WHERE video_id=?)", (title, description, iso(now()), vid, vid))
        return cur.rowcount == 1

    def video(self, vid: str) -> sqlite3.Row | None:
        rows = self.q("SELECT * FROM videos WHERE id=?", vid)
        return rows[0] if rows else None

    def move_video(self, vid: str, frm: str, to: str, reason: str = "") -> None:
        if to not in VIDEO_MOVES[frm]:
            raise ValueError(f"video {vid}: {frm} -> {to} is not an allowed move")
        cur = self.db.execute("UPDATE videos SET state=?, reason=?, updated_at=? WHERE id=? AND state=?",
                              (to, reason, iso(now()), vid, frm))
        if cur.rowcount != 1:
            raise StaleMove(f"video {vid} was not {frm}")
        self.event(f"video:{to}", reason, vid)

    # ------------------------------------------------------------------ posts
    def post(self, vid: str, platform: str) -> sqlite3.Row | None:
        rows = self.q("SELECT * FROM posts WHERE video_id=? AND platform=?", vid, platform)
        return rows[0] if rows else None

    def claim(self, vid: str, platform: str, state: str, **fields) -> None:
        """Start a post. Fails (sqlite3.IntegrityError) if this video already has a post on this platform:
        the primary key is what makes a double post impossible."""
        t = iso(now())
        cols = {"remote_id": "", "container_id": "", "url": "", "publish_at": "", "started_at": t, **fields}
        self.db.execute("INSERT INTO posts (video_id, platform, state, remote_id, container_id, url, publish_at, "
                        "started_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
                        (vid, platform, state, cols["remote_id"], cols["container_id"], cols["url"],
                         cols["publish_at"], cols["started_at"], t))
        self.event(f"{platform}:{state}", json.dumps(fields)[:500], vid, platform)

    def move_post(self, vid: str, platform: str, frm: str, to: str, **fields) -> None:
        if to not in MOVES[frm]:
            raise ValueError(f"{platform} post of {vid}: {frm} -> {to} is not an allowed move")
        sets = ", ".join(f"{k}=?" for k in fields)
        cur = self.db.execute(
            f"UPDATE posts SET state=?, updated_at=?{', ' + sets if sets else ''} "
            "WHERE video_id=? AND platform=? AND state=?",
            (to, iso(now()), *fields.values(), vid, platform, frm))
        if cur.rowcount != 1:
            raise StaleMove(f"{platform} post of {vid} was not {frm}")
        self.event(f"{platform}:{to}", json.dumps({k: v for k, v in fields.items() if k != "last_error"})[:500]
                   + (f" {fields['last_error']}" if fields.get("last_error") else ""), vid, platform)

    def release(self, vid: str, platform: str, reason: str) -> None:
        """Drop an 'uploading' post that the platform is known not to have (refused, or absent from its upload
        list after a crash), so the video can be posted later."""
        cur = self.db.execute("DELETE FROM posts WHERE video_id=? AND platform=? AND state IN ('uploading','cloud')", (vid, platform))
        if cur.rowcount != 1:
            raise StaleMove(f"{platform} post of {vid} was not uploading or in the cloud")
        self.event(f"{platform}:released", reason, vid, platform)

    def fail_step(self, vid: str, platform: str, error: str, *, retry_in_s: float, max_attempts: int,
                  counts: bool = True) -> bool:
        """Record a failed attempt on a post without moving it; after max_attempts it moves to failed.
        counts=False (an outage): retried later without using up a try. Returns True when it gave up."""
        row = self.post(vid, platform)
        attempts = row["attempts"] + int(counts)
        if attempts >= max_attempts:
            self.move_post(vid, platform, row["state"], "failed", attempts=attempts, last_error=error[:1000])
            return True
        self.db.execute("UPDATE posts SET attempts=?, last_error=?, next_try_at=?, updated_at=? "
                        "WHERE video_id=? AND platform=?",
                        (attempts, error[:1000], iso(datetime.fromtimestamp(time.time() + retry_in_s, timezone.utc)),
                         iso(now()), vid, platform))
        self.event(f"{platform}:error", error, vid, platform)
        return False

    # ------------------------------------------------------------------ health, cooldowns, leases
    def set_health(self, key: str, ok: bool, detail: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO health VALUES (?,?,?,?)", (key, int(ok), detail[:1000], iso(now())))

    def health(self, key: str) -> sqlite3.Row | None:
        rows = self.q("SELECT * FROM health WHERE key=?", key)
        return rows[0] if rows else None

    def cool(self, key: str, until: float, reason: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO cooldowns VALUES (?,?,?)", (key, until, reason[:500]))

    def cooling(self, key: str) -> sqlite3.Row | None:
        rows = self.q("SELECT * FROM cooldowns WHERE key=? AND until>?", key, time.time())
        return rows[0] if rows else None

    def lease(self, name: str, seconds: float) -> bool:
        """Take a named lock that frees itself after `seconds` (a crashed run can't block the next one)."""
        # pid first (alive() reads it), then a random part: two ledgers in one process must not share an owner
        me, t = f"{os.getpid()}@{time.time():.0f}@{os.urandom(3).hex()}", time.time()
        with self.tx() as db:
            row = db.execute("SELECT owner, until FROM leases WHERE name=?", (name,)).fetchone()
            # a run killed by a reboot or crash can't release its lock: if its process is gone, the lock is free
            if row and row["until"] > t and alive(int(row["owner"].split("@")[0])):
                return False
            db.execute("INSERT OR REPLACE INTO leases VALUES (?,?,?)", (name, me, t + seconds))
        self._leases[name] = me
        return True

    def renew(self, name: str, seconds: float) -> bool:
        """Push this run's lease `seconds` ahead again; False if it is no longer ours."""
        me = self._leases.get(name)
        if me is None:
            return False
        cur = self.db.execute("UPDATE leases SET until=? WHERE name=? AND owner=?", (time.time() + seconds, name, me))
        return cur.rowcount == 1

    def unlock(self, name: str) -> None:
        """Free this run's lease, and only this run's: a run that outlived its lease (a hand-started tick has no
        3-hour stop) used to delete the lease of the tick that had rightly taken over, letting a third tick start
        beside it (26 Dec)."""
        me = self._leases.pop(name, None)
        if me is None:
            self.db.execute("DELETE FROM leases WHERE name=?", (name,))
        else:
            self.db.execute("DELETE FROM leases WHERE name=? AND owner=?", (name, me))
