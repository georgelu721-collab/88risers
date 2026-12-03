"""Synthesizes out/soundtrack.wav: a light beat plus pops, whooshes and stings
timed to ad.html. No samples, just numpy. Re-run after changing the timeline."""
import numpy as np, wave, os, json, re

# storyboard time -> real time, from the same anchors ad.html uses
SEGS = json.loads(re.search(r'=\s*(\[.*\]);', open('timeline.js').read(), re.S).group(1))
AX = [0] + [s[2] for s in SEGS] + [37.2]
AY = [0] + [s[0] for s in SEGS] + [SEGS[-1][1] + .2]
def real(v):
    return float(np.interp(v, AX, AY)) if v <= AX[-1] else AY[-1] + (v - AX[-1])

SR, DUR = 44100, AY[-1] + 3.2
N = int(SR * DUR)
mix = np.zeros(N)
rng = np.random.default_rng(88)

def put(sig, t, gain=1.0, raw=False):
    i = int((t if raw else real(t)) * SR)
    if i >= N or i < 0: return
    sig = sig[: N - i]
    mix[i:i + len(sig)] += sig * gain

def env(n, attack=0.002, decay=6.0):
    t = np.arange(n) / SR
    return np.minimum(t / attack, 1) * np.exp(-t * decay)

def tone(freq, dur, decay=8.0, f_end=None, shape='sine'):
    n = int(dur * SR); t = np.arange(n) / SR
    f = np.linspace(freq, f_end or freq, n)
    ph = 2 * np.pi * np.cumsum(f) / SR
    w = np.sin(ph) if shape == 'sine' else np.sign(np.sin(ph)) * 0.5 + np.sin(ph) * 0.5
    return w * env(n, decay=decay)

def noise(dur, decay=20.0, smooth=1):
    n = int(dur * SR); w = rng.standard_normal(n)
    if smooth > 1: w = np.convolve(w, np.ones(smooth) / smooth, 'same')
    return w * env(n, decay=decay)

pop = lambda: tone(520, .09, 38, 980)
def whoosh():
    n = int(.34 * SR); w = np.convolve(rng.standard_normal(n), np.ones(24) / 24, 'same')
    return w * np.sin(np.linspace(0, np.pi, n)) ** 2 * 3
ding = lambda: tone(1320, .5, 9) * .6 + tone(1980, .5, 11) * .4
buzz = lambda: tone(150, .28, 7, 110, 'sq')
def hit():
    return tone(55, 1.2, 2.4, 40) + noise(1.2, 5, 6) * .6 + tone(220, 1.2, 3) * .25 + tone(330, 1.2, 3) * .2

# --- beat: playful first act, heavier once the club arrives ---
BPM = 104; beat = 60 / BPM
kick = lambda: tone(120, .22, 16, 45)
hat = lambda: noise(.05, 70)
snap = lambda: noise(.12, 30, 3) + tone(900, .12, 60) * .4
bass_notes = [55, 55, 65.4, 49]          # A, A, C, G
t = 0.0; bar = 0
while t < DUR - 1.6:
    club = t >= real(24.2)
    for b in range(4):
        tt = t + b * beat
        if tt >= DUR - 1.6: break
        put(kick(), tt, .55 if club else .4, True)
        if b in (1, 3): put(snap(), tt, .22, True)
        for h in range(2): put(hat(), tt + h * beat / 2, .07 if not club else .1, True)
        f = bass_notes[bar % 4] * (2 if b == 2 else 1)
        put(tone(f, beat * .8, 5, shape='sq'), tt, .13 if not club else .2, True)
        if not club and b in (0, 2):     # marimba-ish pluck
            put(tone(f * 4 * (1.5 if b == 2 else 1), .3, 14), tt + beat / 2, .09, True)
    t += 4 * beat; bar += 1

# --- timeline events (seconds, from ad.html) ---
for x in [.1, 3.75, 6.25, 8.2, 11.0, 11.7, 11.85, 13.7, 16.4, 17.3, 20.0, 21.7, 22.5, 26.7, 27.4, 29.25, 30.0, 34.0, 35.5, 37.75]:
    put(pop(), x, .45)
for x in [2.15, 6.2, 9.0, 10.95, 13.6, 16.3, 18.3, 19.8, 21.6, 26.6]:
    put(whoosh(), x - .12, .16)
for x in [15.3, 20.6]: put(buzz(), x, .3)
for x in [29.5, 30.25, 34.2]: put(ding(), x, .3)
for x in [24.3, 37.2]: put(hit(), x, .6)
# the rustle
for a, b, hz in [(0, 6.2, 7), (9.0, 10.95, 7), (13.6, 16.3, 2.6), (18.3, 21.6, 6.8)]:
    x = a
    while x < b:
        put(noise(.05, 60, 10), x, .25); x += 1 / (2 * hz)

mix[-int(.8 * SR):] *= np.linspace(1, 0, int(.8 * SR))
mix = np.tanh(mix * 1.3) * .8
os.makedirs('out', exist_ok=True)
with wave.open('out/soundtrack.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
print('wrote out/soundtrack.wav')
