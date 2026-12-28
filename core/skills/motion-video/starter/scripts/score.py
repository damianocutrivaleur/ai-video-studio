"""Composes the sound track: one continuous electronic score plus frame-synced sound effects.

Everything is synthesized here (no samples, no external services, no licences to clear).
The cue sheet from scripts/plan.ts says what happens on which frame; this script puts a sound on it.

Run:  python scripts/score.py     (numpy and scipy)
Out:  public/audio/score.wav      (44.1 kHz, 16-bit stereo)
"""
import json
import os

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, oaconvolve, sosfilt

SR = 44100
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "audio/cues.json"), encoding="utf-8") as fh:
    CUES = json.load(fh)
FPS = CUES["fps"]
TOTAL = CUES["total"] / FPS
N = int((TOTAL + 2.5) * SR)
rng = np.random.default_rng(20261205)  # fixed seed: the same cue sheet always gives the same track

BEAT = 0.5  # 120 BPM
BAR = 4 * BEAT
S16 = BEAT / 4

# ------------------------------------------------------------------ buses

music = np.zeros((N, 2))  # pads, bass, arps: side-chained to the kick
drums = np.zeros((N, 2))
sfx = np.zeros((N, 2))
verb = np.zeros((N, 2))  # reverb send
echo = np.zeros((N, 2))  # ping-pong delay send
kicks = []


def sec(f):
    return f / FPS


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def stereo(sig, pan=0.0):
    if sig.ndim == 2:
        return sig
    a = (pan + 1) * np.pi / 4
    return np.stack([sig * np.cos(a), sig * np.sin(a)], axis=1) * np.sqrt(2)


def add(bus, t, sig, gain=1.0, pan=0.0, send=0.0, delay=0.0):
    i = int(round(t * SR))
    if i >= N or i + len(sig) <= 0:
        return
    st = stereo(sig, pan) * gain
    if i < 0:
        st = st[-i:]
        i = 0
    j = min(N, i + len(st))
    bus[i:j] += st[: j - i]
    if send:
        verb[i:j] += st[: j - i] * send
    if delay:
        echo[i:j] += st[: j - i] * delay


def sos(kind, f, order=2):
    if kind == "band":
        lo, hi = f
        return butter(order, [lo / (SR / 2), min(hi, SR / 2.05) / (SR / 2)], "band", output="sos")
    return butter(order, min(f, SR / 2.05) / (SR / 2), kind, output="sos")


def filt(x, kind, f, order=2):
    return sosfilt(sos(kind, f, order), x, axis=0)


def tt(dur):
    return np.arange(int(dur * SR)) / SR


def saw(freq, dur, phase=0.0):
    n = int(dur * SR)
    if np.isscalar(freq):
        dt = np.full(n, freq / SR)
    else:
        dt = np.asarray(freq)[:n] / SR
    ph = (phase + np.cumsum(dt) - dt[0]) % 1.0
    s = 2 * ph - 1
    m = ph < dt
    x = ph[m] / dt[m]
    s[m] -= x + x - x * x - 1
    m = ph > 1 - dt
    x = (ph[m] - 1) / dt[m]
    s[m] -= x * x + x + x + 1
    return s


def sine_sweep(f, dur):
    """f: array of instantaneous frequency (len = dur*SR) or scalar."""
    n = int(dur * SR)
    if np.isscalar(f):
        return np.sin(2 * np.pi * f * np.arange(n) / SR)
    return np.sin(2 * np.pi * np.cumsum(f[:n]) / SR)


def noise(dur):
    return rng.standard_normal(int(dur * SR))


def fade(sig, a=0.005, r=0.02):
    n = len(sig)
    e = np.ones(n)
    na, nr = min(n, int(a * SR)), min(n, int(r * SR))
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[n - nr :] *= np.linspace(1, 0, nr)
    return sig * (e if sig.ndim == 1 else e[:, None])


# ------------------------------------------------------------------ instruments


def pad(notes, t, dur, cutoff=1400.0, gain=0.12, attack=0.5, release=0.9):
    total = dur + release
    out = np.zeros((int(total * SR), 2))
    for m in notes:
        for k, (cents, pan) in enumerate(zip([-13, -6, 0, 6, 13], [-0.7, -0.35, 0, 0.35, 0.7])):
            v = saw(hz(m) * 2 ** (cents / 1200), total, phase=rng.random())
            out += stereo(v, pan)[: len(out)] / 5
    out = filt(out, "low", cutoff)
    n = len(out)
    e = np.ones(n)
    na = int(attack * SR)
    e[:na] = np.linspace(0, 1, na) ** 1.5
    nr = int(release * SR)
    e[n - nr :] *= np.linspace(1, 0, nr) ** 2
    add(music, t, out * e[:, None], gain / np.sqrt(len(notes)), send=0.35)


def choir(notes, t, dur, gain=0.08):
    total = dur + 1.5
    tm = tt(total)
    out = np.zeros((len(tm), 2))
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * tm)
    for m in notes:
        for cents, pan in zip([-9, 0, 9], [-0.5, 0, 0.5]):
            v = saw(hz(m) * 2 ** (cents / 1200) * vib, total, phase=rng.random())
            out += stereo(v, pan)[: len(out)]
    a = filt(out, "band", (550, 900)) + 0.7 * filt(out, "band", (1000, 1400)) + 0.2 * filt(out, "band", (2400, 3000))
    e = np.minimum(1, tm / 1.2) * np.minimum(1, np.maximum(0, (total - tm) / 1.5))
    add(music, t, a * e[:, None], gain / np.sqrt(len(notes)), send=0.6)


def bass(m, t, dur, gain=0.32):
    n = tt(dur + 0.05)
    sub = np.sin(2 * np.pi * hz(m) * n)
    body = filt(saw(hz(m + 12), dur + 0.05), "low", 750)
    e = np.exp(-n / 0.35) * 0.6 + 0.4
    e *= np.minimum(1, n / 0.004) * np.minimum(1, np.maximum(0, (dur + 0.05 - n) / 0.05))
    add(music, t, (0.35 * sub + 0.75 * body) * e, gain)


def pluck(m, t, gain=0.1, bright=1.0, pan=0.0, length=0.55, delay=0.25):
    n = tt(length)
    f = hz(m)
    s = np.zeros_like(n)
    for h in range(1, 11):
        if f * h > SR / 2.2:
            break
        s += np.sin(2 * np.pi * f * h * n + h) / h * np.exp(-n * (5 + h * 2.2 / bright))
    s *= np.minimum(1, n / 0.002)
    add(music, t, s, gain, pan=pan, send=0.18, delay=delay)


def supersaw_stab(notes, t, gain=0.07, dur=0.22, cutoff=3200):
    total = dur + 0.15
    out = np.zeros((int(total * SR), 2))
    for m in notes:
        for cents, pan in zip([-18, -8, 0, 8, 18], [-0.8, -0.4, 0, 0.4, 0.8]):
            out += stereo(saw(hz(m) * 2 ** (cents / 1200), total, rng.random()), pan)[: len(out)]
    out = filt(out, "low", cutoff)
    n = tt(total)
    e = np.exp(-n / (dur * 0.7)) * np.minimum(1, n / 0.003)
    add(music, t, out * e[:, None], gain / len(notes), send=0.25)


def kick(t, gain=0.9):
    n = tt(0.6)
    f = 54 + 130 * np.exp(-n / 0.025)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-n / 0.17)
    click = filt(noise(0.6), "high", 2500) * np.exp(-n / 0.003) * 0.55
    add(drums, t, body + click, gain)
    kicks.append(t)


def clap(t, gain=0.32):
    n = tt(0.5)
    nz = filt(noise(0.5), "band", (900, 5500))
    e = np.zeros_like(n)
    for o in (0, 0.011, 0.023):
        e += np.where(n >= o, np.exp(-(n - o) / 0.007), 0)
    e += np.exp(-n / 0.13) * 0.5
    tone = np.sin(2 * np.pi * 190 * n) * np.exp(-n / 0.05) * 0.35
    add(drums, t, nz * e * 0.6 + tone, gain, send=0.3)


def hat(t, gain=0.09, opn=False, pan=0.15):
    d = 0.3 if opn else 0.06
    n = tt(d)
    s = filt(noise(d), "high", 7500) * np.exp(-n / (0.09 if opn else 0.018))
    add(drums, t, s, gain, pan=pan)


def tom(t, m=45, gain=0.45):
    n = tt(0.9)
    f = hz(m) * (1 + 0.6 * np.exp(-n / 0.04))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-n / 0.32)
    s += filt(noise(0.9), "low", 900) * np.exp(-n / 0.05) * 0.3
    add(drums, t, s, gain, send=0.45)


def crash(t, gain=0.12):
    n = tt(2.2)
    s = filt(noise(2.2), "high", 4500) * np.exp(-n / 0.7)
    add(drums, t, np.stack([s, np.roll(s, 37)], axis=1), gain, send=0.3)


def braam(t, root=33, dur=3.2, gain=0.22):
    n = tt(dur)
    sig = np.zeros_like(n)
    for m, a in ((root, 1.0), (root + 0.08, 0.8), (root + 12, 0.7), (root + 19, 0.45), (root + 12.1, 0.5)):
        sig += saw(hz(m), dur, rng.random()) * a
    dark = filt(sig, "low", 420)
    bright = filt(sig, "low", 1800)
    w = np.exp(-n / 0.5)
    s = dark * (1 - w) + bright * w
    s += np.sin(2 * np.pi * hz(root) * n) * 0.5
    e = np.minimum(1, n / 0.015) * (0.55 + 0.45 * np.exp(-n / 0.4)) * np.minimum(1, (dur - n) / 1.2)
    add(music, t, s * e, gain, send=0.5)


def impact(t, size=1.0, gain=0.6):
    d = 1.6 + size
    n = tt(d)
    f = 36 + 60 * np.exp(-n / 0.12)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-n / (0.4 + 0.4 * size))
    hit = filt(noise(d), "low", 4000) * np.exp(-n / 0.08) * 0.7
    add(sfx, t, boom * 0.7 + hit, gain * (0.5 + 0.5 * size), send=0.7)


def band_sweep(dur, f0, f1, shape="up"):
    """Noise through a moving band: crossfades eight fixed bands."""
    n = int(dur * SR)
    src = noise(dur)
    centers = np.geomspace(f0, f1, 8) if f1 > f0 else np.geomspace(f1, f0, 8)[::-1]
    pos = np.linspace(0, 1, n)
    if shape == "updown":
        pos = np.sin(np.pi * pos)
    out = np.zeros(n)
    for k, c in enumerate(centers):
        b = filt(src, "band", (c / 1.35, c * 1.35))
        w = np.exp(-(((pos * 7) - k) ** 2) / 1.2)
        out += b * w
    return out


def whoosh(t, dur=0.9, gain=0.22, lo=300, hi=5000, pan_sweep=True):
    n = tt(dur)
    s = band_sweep(dur, lo, hi, "updown") * np.sin(np.pi * n / dur) ** 2
    if pan_sweep:
        p = np.linspace(-0.8, 0.8, len(s))
        a = (p + 1) * np.pi / 4
        st = np.stack([s * np.cos(a), s * np.sin(a)], axis=1) * np.sqrt(2)
        add(sfx, t, st, gain, send=0.3)
    else:
        add(sfx, t, s, gain, send=0.3)


def riser(t_end, dur, gain=0.25):
    n = tt(dur)
    s = band_sweep(dur, 250, 7000) * (n / dur) ** 2
    f = 110 * (12 ** (n / dur))
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * (n / dur) ** 3 * 0.25
    add(sfx, t_end - dur, s + tone, gain, send=0.4)


def blip(t, m=81, gain=0.12, dur=0.22, pan=0.0, delay=0.25):
    n = tt(dur)
    f = hz(m)
    s = (np.sin(2 * np.pi * f * n + 0.6 * np.sin(2 * np.pi * f * 2 * n) * np.exp(-n / 0.02)) + 0.25 * np.sin(4 * np.pi * f * n)) * np.exp(-n / 0.06)
    add(sfx, t, s * np.minimum(1, n / 0.001), gain, pan=pan, send=0.15, delay=delay)


def bell(t, m=88, gain=0.14):
    n = tt(1.6)
    f = hz(m)
    s = sum(a * np.sin(2 * np.pi * f * r * n) * np.exp(-n / d) for r, a, d in ((1, 1, 0.6), (2.01, 0.45, 0.35), (3.0, 0.25, 0.2), (4.2, 0.15, 0.12)))
    add(sfx, t, s * np.minimum(1, n / 0.002), gain, send=0.35, delay=0.2)


def key_tap(t, heavy=False):
    n = tt(0.08)
    g = 0.7 + 0.3 * rng.random()
    click = filt(noise(0.08), "band", (1800, 7000)) * np.exp(-n / 0.0035)
    f0 = (150 if heavy else 210) * (0.93 + 0.14 * rng.random())
    thock = np.sin(2 * np.pi * f0 * n) * np.exp(-n / (0.03 if heavy else 0.016))
    s = click * 0.55 + thock * (0.8 if heavy else 0.5)
    add(sfx, t + rng.random() * 0.008, s, 0.22 * g * (1.3 if heavy else 1), pan=(rng.random() - 0.5) * 0.3, send=0.05)


def zap(t, gain=0.22):
    d = 0.42
    n = tt(d)
    f = 2400 * (180 / 2400) ** (n / 0.3)
    f = np.maximum(f, 120)
    s = saw(f, d)
    s = np.repeat(s[::6], 6)[: len(n)]
    s = np.round(s * 24) / 24
    s = s * np.exp(-n / 0.13) * 0.6 + filt(noise(d), "band", (2000, 8000)) * np.exp(-n / 0.03) * 0.4
    thud = np.sin(2 * np.pi * 60 * n) * np.exp(-n / 0.12)
    add(sfx, t, s + thud * 0.7, gain, send=0.25, delay=0.3)


def tick(t, gain=0.05, m=100):
    n = tt(0.02)
    s = np.sin(2 * np.pi * hz(m) * n) * np.exp(-n / 0.004)
    add(sfx, t, s, gain, pan=(rng.random() - 0.5) * 0.5)


def shimmer(t, dur, gain=0.06, density=14):
    scale = [81, 84, 86, 88, 91, 93, 96, 98, 100]
    for _ in range(int(dur * density)):
        tg = t + rng.random() * dur
        m = scale[rng.integers(len(scale))]
        n = tt(0.35)
        s = np.sin(2 * np.pi * hz(m) * n) * np.exp(-n / 0.1) * np.minimum(1, n / 0.01)
        add(sfx, tg, s, gain * (0.4 + 0.6 * rng.random()), pan=rng.random() * 1.6 - 0.8, send=0.6)


def rumble(t, dur, gain=0.3):
    n = tt(dur)
    lowv = filt(noise(dur), "low", 140)
    f = 38 * (2 ** (n / dur))
    growl = filt(saw(f, dur), "low", 260)
    e = (n / dur) ** 1.2 * np.minimum(1, (dur - n) / 0.4)
    add(sfx, t, (lowv * 1.4 + growl * 0.6) * e, gain, send=0.2)


def scan(t, dur, gain=0.12):
    n = tt(dur)
    s = band_sweep(dur, 700, 3500) * 0.6 + np.sin(2 * np.pi * 220 * n) * 0.15 * (1 + np.sin(2 * np.pi * 30 * n))
    s *= np.sin(np.pi * n / dur) ** 0.5
    add(sfx, t, s, gain, send=0.2)


def snare_roll(t0, t1, gain=0.18):
    t = t0
    step = 0.125
    while t < t1:
        p = (t - t0) / (t1 - t0)
        clap(t, gain * (0.3 + 0.7 * p))
        step = 0.125 if p < 0.5 else (0.0625 if p < 0.8 else 0.03125)
        t += step


# ------------------------------------------------------------------ harmony

AM = dict(pad=[57, 60, 64, 71], bass=33, arp=[69, 72, 76, 81])
FM = dict(pad=[53, 57, 60, 64], bass=29, arp=[65, 69, 72, 77])
CM = dict(pad=[55, 60, 64, 67], bass=36, arp=[67, 72, 76, 79])
GM = dict(pad=[55, 59, 62, 69], bass=31, arp=[67, 71, 74, 79])
EM = dict(pad=[52, 55, 59, 66], bass=28, arp=[64, 67, 71, 76])
PROG = [AM, FM, CM, GM]
ARP = [0, 1, 2, 3, 2, 1, 2, 3, 0, 1, 2, 3, 2, 3, 1, 2]

# ------------------------------------------------------------------ arrangement: one continuous track
# One bar grid from before the first frame to the final chord, which lands with the closing card.
# Layers enter and stay: nothing stops, restarts or ducks when the picture changes.

S = {s["name"]: sec(s["f"]) for s in CUES["sections"]}
T_END = S["thanks"]
NB = int(np.ceil(T_END / BAR))


def at(t, pts):
    xs, ys = zip(*pts)
    return float(np.interp(t, xs, ys))


def bar_of(t):
    """Start of the bar that contains t: a layer enters on the downbeat at or before its section."""
    return T_END - np.ceil((T_END - t) / BAR - 1e-9) * BAR


C1, C2 = bar_of(S["ch1"]), bar_of(S["ch2"])  # add a line per chapter as the film grows
L_PAD = [(0, 0.12), (C1, 0.16), (T_END, 0.17)]
L_CUT = [(0, 600), (C1, 1400), (C2, 2000), (T_END, 3000)]
L_ARP = [(0.5, 0.0), (C1, 0.7), (C2, 1.0)]
L_BASS = [(C1 - 1, 0.0), (C1 + 1, 0.7), (C2, 1.0)]

for i in range(NB):
    tb = T_END - (NB - i) * BAR
    rel = i - NB  # the last bar before the final chord is -1, so it is always G
    ch = PROG[rel % 4]
    cut = at(tb, L_CUT)
    pad(ch["pad"], tb, BAR, cutoff=cut, gain=at(tb, L_PAD))
    for s in range(16):
        t = tb + s * S16
        if t < 0:
            continue
        if tb >= C1 or s % 2 == 0:
            pluck(ch["arp"][ARP[s]], t, gain=0.115 * at(t, L_ARP), bright=0.7 + 0.5 * (cut - 1000) / 1500, pan=0.35 if s % 2 else -0.35)
        lb = at(t, L_BASS)
        if lb > 0 and s % 2 == 0:
            bass(ch["bass"], t, 0.2, gain=0.19 * lb)
        if tb >= C1 and s % 4 == 2:
            hat(t, 0.12)
        if tb >= C2 and s in (3, 6, 11, 14):
            supersaw_stab([n + 12 for n in ch["pad"][:3]], t, gain=0.05)
    if tb >= C1:
        for q in range(4):
            kick(tb + q * BEAT, 0.7)
    if tb >= C2:
        clap(tb + BEAT, 0.22)
        clap(tb + 3 * BEAT, 0.22)
    if rel == -1:
        for k, m in enumerate([50, 47, 45, 43]):
            tom(tb + 3 * BEAT + k * S16, m, 0.3)

# the final chord: G resolves to C and rings out under the closing card
ring = TOTAL - T_END
kick(T_END, 0.8)
crash(T_END, 0.14)
pad([48, 55, 60, 62, 64, 67, 72], T_END, ring - 1.0, cutoff=2200, gain=0.17, attack=0.05, release=2.5)
choir([60, 64, 67, 72], T_END, ring - 0.8, gain=0.06)
bass(24, T_END, ring - 0.6, gain=0.2)

# ------------------------------------------------------------------ sound effects on cues
# One branch per cue type. Keep the palette small: the same action always makes the same sound.
for c in CUES["cues"]:
    t, k, v = sec(c["f"]), c["type"], c.get("v")
    if k == "key":
        key_tap(t)
    elif k == "space":
        key_tap(t, heavy=True)
    elif k == "title":
        riser(t, 1.3, gain=0.22)
        impact(t, 1.0, 0.6)
        braam(t, 33, 3.4, 0.2)
        crash(t, 0.1)
    elif k == "chapter":
        whoosh(t - 0.35, 1.0, 0.24)
        impact(t, 0.6, 0.45)
        crash(t, 0.1)
    elif k == "card":
        blip(t, 81, 0.1)
    elif k == "hero":
        whoosh(t - 0.4, 0.9, 0.2)
        impact(t, 0.8, 0.5)
        braam(t, 33, 2.8, 0.15)
    elif k == "bar":
        tick(t, 0.035, 76 + int(v) * 0.6)
    elif k == "best":
        bell(t, 88, 0.12)
    elif k == "thanks":
        bell(t, 84, 0.07)
        shimmer(t + 0.3, 3.0, 0.035)
    else:
        raise SystemExit(f"cue type without a sound: {k}")

# ------------------------------------------------------------------ mix

def make_ir(seconds=3.0):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal((n, 2)) * np.exp(-t / (seconds / 6.9))[:, None]
    ir = filt(ir, "low", 6500)
    ir[: int(0.015 * SR)] = 0
    return ir / np.sqrt(np.sum(ir**2, axis=0))


# side-chain: duck pads/bass/arps under every kick
env = np.zeros(N)
klen = int(0.3 * SR)
kshape = np.exp(-np.arange(klen) / (0.09 * SR))
for kt in kicks:
    i = int(kt * SR)
    j = min(N, i + klen)
    env[i:j] = np.maximum(env[i:j], kshape[: j - i])
music *= (1 - 0.45 * env)[:, None]

# ping-pong delay (dotted eighth)
d = int(0.375 * SR)
wet = np.zeros_like(echo)
src = filt(echo, "low", 4500)
for k in range(1, 5):
    g = 0.45**k
    side = k % 2
    seg = src[: N - k * d, 1 - side] if k * d < N else None
    if seg is not None:
        wet[k * d :, side] += seg * g

ir = make_ir(3.0)
rev = oaconvolve(verb + wet * 0.3, ir, axes=0)[:N]

mix = music * 0.9 + drums * 0.85 + sfx * 0.9 + wet * 0.55 + rev * 0.32
mix = filt(mix, "high", 30)
# tilt: less sub, more presence and air
mix = mix - 0.45 * filt(mix, "low", 75) + 0.5 * filt(mix, "high", 3500) + 0.25 * filt(mix, "band", (1000, 3500))

# loudness: bring the busy parts to a steady level, then soft-clip and keep 1 dB of headroom
win = int(0.4 * SR)
c = np.concatenate([[0.0], np.cumsum(np.mean(mix**2, axis=1))])
rms = np.sqrt(np.maximum(0, (c[win:] - c[:-win]) / win))
ref = np.percentile(rms[int(C1 * SR) : int(T_END * SR)], 90)
mix *= 0.2 / ref
mix = np.tanh(1.3 * mix) / np.tanh(1.3)
mix *= 0.89 / np.max(np.abs(mix))

# fade the tail
tail = int(1.5 * SR)
end = int((TOTAL + 0.3) * SR)
mix[end - tail : end] *= np.linspace(1, 0, tail)[:, None]
mix = mix[:end]

out = os.path.join(ROOT, "public/audio/score.wav")
os.makedirs(os.path.dirname(out), exist_ok=True)
wavfile.write(out, SR, (mix * 32767).astype(np.int16))
print(f"wrote {out}: {len(mix) / SR:.1f} s, peak {np.max(np.abs(mix)):.2f}")
