"""Story craft tools for Clipper Army: playbook-based writer and pre-post checker.

See docs/research/storytelling-playbook-2026-12-16.md for the rules and sources.
"""

from .report import Report, build
from .script_check import Check, check_script
from .writer import check, write_story

__all__ = ["Check", "Report", "build", "check", "check_script", "write_story"]
