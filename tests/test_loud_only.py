"""Loudness alone is not a moment: it needs a second signal, or the AI must find tension in the 2 minutes around it."""
from unittest import mock

import numpy as np
from clipper import scout


def _judge(parts, tension=None, fame=None):
    cand = {"t": 100.0, "parts": parts, "type": "reaction", "score": 5.0, "fame": fame or {}}
    with mock.patch.object(scout, "refine_reaction", return_value=100.0), \
         mock.patch.object(scout, "window_lines", return_value=[{"start": 99.0, "end": 101.0, "text": "no way"}]), \
         mock.patch("clipper.llm.available", return_value=tension is not None), \
         mock.patch("clipper.llm.ask", return_value=f'{{"score": {tension or 0}, "why": "x"}}'):
        return scout.judge_window("a.m4a", 0.0, cand, streamer="S", platform="kick", use_llm=False,
                                  loud=(np.arange(200.0), np.zeros(200)))


def test_loud_only_needs_tension():
    assert _judge({"loudness": 5.0}, tension=3) == []
    assert _judge({"loudness": 5.0}, tension=None) == []     # no AI key: dropped, never let through
    assert len(_judge({"loudness": 5.0}, tension=8)) == 1


def test_second_signal_skips_the_check():
    assert len(_judge({"loudness": 5.0, "clips": 2.0})) == 1
    assert len(_judge({"loudness": 5.0}, fame={"most_replayed": 0.9})) == 1
