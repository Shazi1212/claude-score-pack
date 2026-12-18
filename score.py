"""Score the silent film from its own source code.

Reads inner/index.html, finds every GSAP line marked `// sfx:<name>`, takes the exact
time of that motion from the line itself (position argument, plus `duration` for
`@end`), and synthesises one sound for it. No samples, no sound files: every sound is
numpy maths. Writes audio/soundtrack.wav (48 kHz stereo) and t/cues.json.

Usage: python3 score.py [path/to/index.html]
"""
import json, re, sys, wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 and __name__ == '__main__' else HERE / 'film' / 'index.html'
SR = 48000
FPS = 30
rng = np.random.default_rng(7)


# ---------- read the source ----------
def read_cues():
    cues = []
    for n, line in enumerate(SRC.read_text().splitlines(), 1):
        m = re.search(r'//\s*sfx:(\w+)(?:\*(\d+)@([\d.]+))?(@end)?', line)
        if not m:
            continue
        name, reps, step, at_end = m.group(1), m.group(2), m.group(3), m.group(4)
        code = line.split('//')[0]
        pos = float(re.findall(r',\s*([\d.]+)\s*\)\s*;\s*$', code)[0])
        dur = re.search(r'duration:\s*([\d.]+)', code)
        dur = float(dur.group(1)) if dur else 0.0
        t = pos + dur if at_end else pos
        for i in range(int(reps or 1)):
            tt = t + i * float(step or 0)
            cues.append({'t': round(tt, 3), 'frame': round(tt * FPS), 'sound': name,
                         'i': i, 'n': int(reps or 1), 'dur': dur, 'line': n,
                         'code': code.strip()})
    return sorted(cues, key=lambda c: c['t'])


# ---------- tools ----------
def tt(d): return np.arange(int(d * SR)) / SR
def env(d, k): return np.exp(-tt(d) * k)
def noise(d): return rng.normal(size=int(d * SR))
def bp(x, lo, hi, order=2): return sosfilt(butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
def lp(x, f, order=2): return sosfilt(butter(order, f, 'lowpass', fs=SR, output='sos'), x)
def hp(x, f, order=2): return sosfilt(butter(order, f, 'highpass', fs=SR, output='sos'), x)
def sweep(f0, f1, d, curve=1.0):
    t = tt(d); f = f0 + (f1 - f0) * (t / d) ** curve
    return np.sin(2 * np.pi * np.cumsum(f) / SR)
def sweep_noise(f0, f1, d, steps=24):
    """noise whose band moves from f0 to f1 (block-wise band-pass, crossfaded)"""
    n = int(d * SR); out = np.zeros(n); src = noise(d + .05)
    edges = np.linspace(0, n, steps + 1).astype(int)
    for k in range(steps):
        fc = f0 * (f1 / f0) ** (k / (steps - 1))
        seg = bp(src, fc * .7, min(fc * 1.4, SR / 2 - 100))[:n]
        w = np.zeros(n); a, b = edges[k], edges[k + 1]; pad = (b - a) // 2
        w[max(a - pad, 0):min(b + pad, n)] = np.hanning(min(b + pad, n) - max(a - pad, 0))
        out += seg * w
    return out / (np.abs(out).max() + 1e-9)
def norm(x, g=1.0): return x / (np.abs(x).max() + 1e-9) * g


# ---------- the sounds ----------
def thud(d=.5, f0=150, f1=42, g=1.0):
    body = sweep(f0, f1, d, .35) * env(d, 9)
    click = lp(noise(d), 2500) * env(d, 90) * .5
    return norm(body + click, g)
def thud_soft(): return thud(.35, 190, 70, .55)
def tap(): return norm(np.sin(2 * np.pi * 950 * tt(.06)) * env(.06, 70) + hp(noise(.06), 3000) * env(.06, 200) * .4, .35)
def tick(f=2400, g=.28):
    return norm(np.sin(2 * np.pi * f * tt(.045)) * env(.045, 110) + hp(noise(.045), 5000) * env(.045, 300) * .6, g)
PENTA = [523.25, 587.33, 659.25, 783.99, 880.0]
def tick_row(i):
    f = PENTA[i % 5] * (2 if i >= 5 else 1) * (2 if i >= 10 else 1)
    t = tt(.22); x = (np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * 2 * f * t)) * env(.22, 22)
    return norm(x, .22)
def whoosh(d):
    x = sweep_noise(300, 4500, d) * np.linspace(0, 1, int(d * SR)) ** 2.2
    return norm(x, .55)
def boom():
    d = 1.8; sub = np.sin(2 * np.pi * np.cumsum(np.linspace(70, 38, int(d * SR))) / SR) * env(d, 2.6)
    burst = lp(noise(d), 900) * env(d, 14)
    return norm(np.tanh(1.6 * (sub + .45 * burst)), .95)
def hit(big=False):
    d = 1.1 if big else .45
    body = sweep(220 if big else 180, 50, d, .3) * env(d, 5 if big else 12)
    snap = bp(noise(d), 1200, 6000) * env(d, 45) * .55
    x = np.tanh(1.4 * (body + snap))
    return norm(x, .9 if big else .7)
def pop():
    d = .09; return norm(sweep(280, 1400, d, .6) * env(d, 38), .5)
def swish(d):
    x = sweep_noise(5000, 600, d) * np.hanning(int(d * SR)) ** .8
    return norm(x, .4)
def shimmer():
    d = 1.4; out = np.zeros(int(d * SR))
    notes = [1046.5, 1318.5, 1568.0, 2093.0, 1568.0, 1318.5, 1760.0, 2093.0, 2637.0]
    for k, f in enumerate(notes):
        t = tt(.6); s = np.sin(2 * np.pi * f * t) * env(.6, 7)
        a = int(k * .09 * SR); out[a:a + len(s)] += s[:len(out) - a]
    return norm(out * (1 - np.linspace(0, .6, len(out))), .25)
def suck(d):
    x = sweep_noise(5000, 250, d) * np.linspace(0, 1, int(d * SR)) ** 3
    return norm(x, .45)
def riser(d):
    t = tt(d); f = 160 * (6 ** (t / d))
    tone = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * .25 + np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR) * .4
    x = lp(tone, 2200) * (t / d) ** 1.6 + sweep_noise(400, 6000, d) * (t / d) ** 2.5 * .5
    return norm(x, .38)
def bell(f, d, g):
    t = tt(d); mod = np.sin(2 * np.pi * f * 1.4 * t) * 2.2 * env(d, 3)
    return norm(np.sin(2 * np.pi * f * t + mod) * env(d, 3.2), g)
def ding(): return bell(1318.5, 1.6, .45)
def knock(f=230, g=.6):
    d = .2; t = tt(d)
    x = (np.sin(2 * np.pi * f * t) + .6 * np.sin(2 * np.pi * f * 2.7 * t) + .3 * np.sin(2 * np.pi * f * 5.4 * t)) * env(d, 30)
    return norm(x + bp(noise(d), 800, 3000) * env(d, 160) * .5, g)
def knock_low(): return knock(150, .75)
def chime(): return bell(1046.5, 2.4, .4) + bell(1568.0, 2.4, .25)
def click(): return tick(3200, .25)

def make(c):
    s = c['sound']
    table = {'thud': lambda: thud(), 'thud_soft': thud_soft, 'tap': tap, 'tick': lambda: tick(),
             'tick_row': lambda: tick_row(c['i']), 'whoosh': lambda: whoosh(c['dur'] or .5), 'boom': boom,
             'hit': lambda: hit(), 'hit_big': lambda: hit(True), 'pop': pop, 'swish': lambda: swish(c['dur'] or .45),
             'shimmer': shimmer, 'suck': lambda: suck(c['dur'] or .5), 'riser': lambda: riser(c['dur'] or 1.4),
             'ding': ding, 'knock': lambda: knock(), 'knock_low': knock_low, 'chime': chime, 'click': click}
    return table[s]()



# ---------- the bed: a quiet chord pad, also made in code ----------
def pad(total, changes):
    chords = [[110, 164.8, 220, 261.6], [87.3, 130.8, 174.6, 220], [98, 146.8, 196, 246.9],
              [130.8, 196, 261.6, 329.6], [110, 164.8, 220, 277.2]]
    out = np.zeros(int(total * SR)); bounds = [0] + changes + [total]
    for k in range(len(bounds) - 1):
        a, b = bounds[k], bounds[k + 1]; d = b - a + .6; t = tt(d); seg = np.zeros(len(t))
        for f in chords[k % len(chords)]:
            for det in (-.6, .6):
                seg += 2 * ((t * (f + det)) % 1) - 1
        seg = lp(seg, 900) * np.minimum(1, t / .4) * np.minimum(1, (d - t) / .6)
        i = int(a * SR); out[i:i + len(seg)] += seg[:len(out) - i]
    return norm(out, .09)


def main():
    cues = read_cues()
    total = float(re.search(r'data-duration="([\d.]+)"', SRC.read_text()).group(1))
    L = np.zeros(int((total + 2.5) * SR)); R = np.zeros_like(L)
    for c in cues:
        x = make(c); start = c['t']
        i = max(int(start * SR), 0); x = x[:len(L) - i]
        pan = {'tick_row': -.6 + 1.2 * c['i'] / max(c['n'] - 1, 1), 'tick': .15}.get(c['sound'], 0)
        L[i:i + len(x)] += x * np.sqrt((1 - pan) / 2) * 1.41
        R[i:i + len(x)] += x * np.sqrt((1 + pan) / 2) * 1.41
    # one shared room: seeded noise impulse response, mixed in low
    irL = lp(rng.normal(size=int(1.6 * SR)) * env(1.6, 3.5), 5000) / 40
    irR = lp(rng.normal(size=int(1.6 * SR)) * env(1.6, 3.5), 5000) / 40
    wetL, wetR = fftconvolve(L, irL)[:len(L)], fftconvolve(R, irR)[:len(R)]
    changes = [c['t'] for c in cues if c['sound'] in ('boom', 'swish', 'thud') and c['t'] > 3][:4]
    bed = pad(total + 2.5, changes)
    L = L + .35 * wetL + bed; R = R + .35 * wetR + bed
    st = np.stack([L, R], 1)[:int(total * SR)]
    st = np.tanh(st / (np.abs(st).max() + 1e-9) * 1.3) * .89
    (HERE / 'audio').mkdir(exist_ok=True)
    with wave.open(str(HERE / 'audio' / 'soundtrack.wav'), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype('<i2').tobytes())
    (HERE / 't').mkdir(exist_ok=True)
    json.dump(cues, open(HERE / 't' / 'cues.json', 'w'), indent=1)
    kinds = sorted({c['sound'] for c in cues})
    print(f'{len(cues)} sounds from {len({c["line"] for c in cues})} marked lines, {len(kinds)} kinds: {", ".join(kinds)}')


if __name__ == '__main__':
    main()
