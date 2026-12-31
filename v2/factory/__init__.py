"""The v2 content factory: one ledger (SQLite) and one idempotent `tick` that moves every video forward.

Design: docs/research/system-design-2026-12-17.md. Every stage reads its work from the ledger and writes its result
back, so a crash or a day with the laptop off resumes exactly where it stopped, and nothing is posted twice.
"""
