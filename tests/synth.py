"""SYNTHETIC test audio generator (not real stream audio): harmonic 'voice' tones with random
pitch + formant-ish tilt, noise bursts and short silences, so spectra vary like real audio."""
import numpy as np
SR = 16000
def synth_source(seconds, sr=SR, seed=1):
    r = np.random.default_rng(seed)
    n = int(seconds * sr); out = np.zeros(n, np.float32); t = 0
    while t < n:
        L = int(r.uniform(0.1, 0.5) * sr); L = min(L, n - t)
        if L < 64: break
        kind = r.random()
        tt = np.arange(L) / sr
        if kind < 0.55:   # voiced: harmonics of random f0 with random spectral envelope
            f0 = r.uniform(90, 320) * (1 + 0.1 * np.sin(2*np.pi*r.uniform(1,4)*tt))
            ph = 2*np.pi*np.cumsum(f0)/sr
            amps = r.uniform(0, 1, 30) * np.exp(-np.arange(30) / r.uniform(2, 12))
            sig = sum(a*np.sin((h+1)*ph) for h, a in enumerate(amps))
        elif kind < 0.85: # noise burst with random tilt
            k = int(r.integers(1, 30)); sig = np.convolve(r.standard_normal(L), np.ones(k)/k, mode="same")[:L]
        else:             # silence
            sig = np.zeros(L)
        env = np.hanning(L) * r.uniform(0.05, 1.0)
        out[t:t+L] += (sig * env).astype(np.float32)
        t += int(L * r.uniform(0.7, 1.1)) if L > 0 else 1
    return out / (np.abs(out).max() + 1e-9) * 0.8
def sweep(seconds, sr=SR, f1=300, f2=4000, amp=0.5):
    tt = np.arange(int(seconds*sr))/sr
    f = np.geomspace(f1, f2, len(tt)); return (amp*np.sin(2*np.pi*np.cumsum(f)/sr)).astype(np.float32)
