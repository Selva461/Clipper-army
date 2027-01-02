"""The nudity model is shared by parallel renders (16 Dec 2026: heap-corruption crash 0xC0000374
mid-batch). Concurrent scoring must not crash and must give the same scores as one thread."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

from clipper import nsfw


@pytest.mark.skipif(not nsfw.MODEL.exists(), reason="nsfw.onnx not installed")
def test_parallel_scores_match_serial():
    rng = np.random.default_rng(0)
    batches = [rng.integers(0, 255, (16, 320, 180, 3), dtype=np.uint8) for _ in range(8)]
    serial = [nsfw._scores(b) for b in batches]
    with ThreadPoolExecutor(8) as ex:
        for _ in range(5):
            parallel = list(ex.map(nsfw._scores, batches))
            for s, p in zip(serial, parallel):
                np.testing.assert_allclose(s, p, atol=1e-5)
