"""空拍配樂和環境音，全部用程式合成。用法：python3 sound.py 輸出.wav"""
import os
import subprocess
import sys
import types
import wave

import numpy as np

for name, attr in (('bpy', None), ('mathutils', 'Vector')):  # 只借 flight.py 的路線，不開 Blender
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        if attr:
            setattr(m, attr, None)
        sys.modules[name] = m
import flight

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
N = int(flight.END * SR)
T = np.arange(N) / SR
BAR = 3.45  # 第 11 小節（37.95 秒）剛好停在老家門口
BEAT = BAR / 4
rng = np.random.default_rng(7)
NOTE = {n: i for i, n in enumerate(['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'])}


def hz(n):
    return 440 * 2 ** ((NOTE[n[:-1]] + 12 * int(n[-1]) - 57) / 12)


def band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / np.sqrt(1 + (f / hi) ** 6)
    if lo:
        g = g / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** 6)
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def noise(lo, hi):
    x = np.stack([band(rng.standard_normal(N), lo, hi) for _ in range(2)])
    return x / x.std()


def curve(points):
    t, v = zip(*points)
    return np.interp(T, t, v)


def drift(low, high, period):
    k = int(flight.END / period) + 3
    return np.interp(T, np.arange(k) * period, rng.uniform(low, high, k))


def add(bus, sec, tone, gain=1., pan=0.):
    i = round(sec * SR)
    tone = tone[:max(0, N - i)]
    a = (pan + 1) * np.pi / 4
    bus[0, i:i + len(tone)] += tone * gain * np.cos(a)
    bus[1, i:i + len(tone)] += tone * gain * np.sin(a)


def bell(f, partials, decay, length):
    t = np.arange(int(length * SR)) / SR
    out = sum(a * np.sin(2 * np.pi * f * r * t + i) * np.exp(-t / (decay / r ** .8)) for i, (r, a) in enumerate(partials))
    return out * np.minimum(t / .004, 1) * np.minimum((length - t) / .3, 1)


def pad(notes, length):
    t = np.arange(int(length * SR)) / SR
    env = np.minimum(t / 1.1, 1) * np.minimum((length - t) / 1.3, 1)
    env = np.sin(np.clip(env, 0, 1) * np.pi / 2) ** 2
    side = []
    for s in (-1, 1):
        x = 0
        for n in notes:
            for d in (-.0022, .0009, .0025):
                f = hz(n) * (1 + s * d)
                x = x + sum(np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6.28)) / k ** 2.2 for k in range(1, 6))
        side.append(x * env / len(notes) / 3)
    return np.stack(side)


def room(x, seconds, lo, hi):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    size = N + n
    out = []
    for c in x:
        ir = band(rng.standard_normal(n), lo, hi) * np.exp(-6.9 * t / seconds) * np.minimum(t / .02, 1)
        ir /= np.sqrt((ir ** 2).sum())
        out.append(np.fft.irfft(np.fft.rfft(c, size) * np.fft.rfft(ir, size), size)[:N])
    return np.stack(out)


def wind():
    s, q = flight.path()
    speed = np.interp(T, s, np.linalg.norm(np.gradient(q[:, :3], 1 / flight.RATE, axis=0), axis=1))
    v = np.clip(speed / 130, 0, 1)
    gust = drift(.6, 1.15, .9)
    return (noise(90, 300) * .7 * (.25 + .75 * v) + noise(300, 900) * .75 * v ** 1.3 + noise(900, 2400) * .22 * v ** 2) * gust


def city():
    level = curve([(0, .7), (5, .5), (9, .12), (15, .12), (18, .45), (20, .8), (26, .75), (34, .65), (37, 1), (41, 1)])
    return (noise(60, 200) * .6 + noise(200, 700) * .5 + noise(700, 1800) * .12) * level * drift(.75, 1.1, 1.7)


def temple():
    out = np.zeros((2, N))
    tone = [(.5, .55), (1, 1), (1.19, .5), (1.5, .28), (2, .4), (2.74, .2), (3.76, .1)]
    add(out, 3 * BAR, bell(hz('D3'), tone, 4.2, 9), 1, .1)
    add(out, 4 * BAR, bell(hz('D3'), tone, 4.2, 9), .55, .1)
    return out


def school():
    out = np.zeros((2, N))
    tone = [(1, 1), (2, .45), (3, .22), (4.2, .1)]
    for i, n in enumerate(['F#5', 'D5', 'E5', 'A4', 'A4', 'E5', 'F#5', 'D5']):
        add(out, 6 * BAR + BEAT + i * BEAT * 2 / 3, bell(hz(n), tone, .9, 2.2), 1, .25)
    return out


CHORDS = [('D2', 'A3', 'D4', 'F#4'), ('B2', 'F#3', 'B3', 'D4'), ('G2', 'G3', 'B3', 'D4'), ('D2', 'A3', 'D4', 'F#4'),
          ('A2', 'E3', 'A3', 'C#4'), ('B2', 'F#3', 'B3', 'D4'), ('D2', 'A3', 'D4', 'F#4'), ('G2', 'G3', 'B3', 'D4'),
          ('E2', 'G3', 'B3', 'E4'), ('G2', 'G3', 'B3', 'D4'), ('A2', 'E3', 'A3', 'C#4'), ('D2', 'A3', 'D4', 'F#4')]
# 小節、拍、音
TUNE = [(1, 2, 'F#5'), (1, 3, 'E5'), (2, 0, 'D5'), (2, 2, 'B4'), (3, 0, 'A4'), (3, 2, 'D5'), (3, 3, 'E5'), (4, 0, 'E5'), (4, 2, 'C#5'), (5, 0, 'D5'), (5, 2, 'F#5'),
        (8, 0, 'G5'), (8, 1.5, 'F#5'), (8, 2, 'E5'), (9, 0, 'D5'), (9, 2, 'B4'), (9, 3, 'D5'), (10, 0, 'E5'), (10, 2, 'C#5'), (11, 0, 'D5')]


def score():
    """每個音：開始、結束、MIDI 音高、力度。踏板踩到換和弦才放。"""
    r, out = np.random.default_rng(3), []
    midi = lambda n: NOTE[n[:-1]] + 12 * int(n[-1]) + 12

    def hit(sec, bar, n, force):
        end = flight.END if bar >= 11 else (bar + 1) * BAR + .12
        out.append((max(0, sec + r.normal(0, .009)), end, midi(n), int(np.clip(force + r.normal(0, 3), 15, 100))))
    for b, (bass, *up) in enumerate(CHORDS):
        swell = 6 * np.sin(np.pi * b / 11)
        hit(b * BAR, b, bass, 44 + swell)
        if b == 11:
            for k, n in enumerate(up):
                hit(b * BAR + .06 + k * .07, b, n, 40)
            continue
        for k, n in enumerate([up[0], up[1], up[2], up[1], up[2], up[1]]):
            hit(b * BAR + (k + 1) * BEAT / 2 + (.0 if k < 5 else BEAT / 2), b, n, 30 + swell + (4 if k == 3 else 0))
    for b, beat, n in TUNE:
        hit(b * BAR + beat * BEAT + (.25 if b == 11 else .012), b, n, 58 + 6 * np.sin(np.pi * b / 11) - (12 if b == 11 else 0))
    return sorted(out)


def samples():
    """真鋼琴錄音：Salamander Grand Piano，Alexander Holm，CC-BY 3.0。回傳 {MIDI 音高: 波形}。"""
    out, folder = {}, os.path.join(HERE, 'data/salamander')
    for name in sorted(os.listdir(folder)):
        if not name.endswith('.ogg'):
            continue
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(folder, name), '-ar', str(SR), '-ac', '2', '-f', 'f32le', '-'], check=True, capture_output=True).stdout
        x = np.frombuffer(raw, '<f4').reshape(-1, 2).T.astype(float)
        peak = np.abs(x).max(0)
        x = x[:, max(0, int(np.argmax(peak > peak.max() * .02)) - 150):]
        out[NOTE[name[:-5].replace('s', '#')] + 12 * int(name[-5]) + 12] = x
    return out


def strike(bank, pitch, force, length):
    root = min(bank, key=lambda m: abs(m - pitch))
    n = int(length * SR)
    pos = np.arange(n) * 2 ** ((pitch - root) / 12)
    x = np.stack([np.interp(pos, np.arange(bank[root].shape[1]), c, right=0) for c in bank[root]])
    f = np.fft.rfftfreq(n, 1 / SR)
    soft = 1 / np.sqrt(1 + (f / (900 + 90 * force)) ** 2)  # 彈得輕，音色就悶一點
    x = np.fft.irfft(np.fft.rfft(x) * soft, n) * (force / 100) ** 1.5
    t = np.arange(n)
    return x * np.minimum(t / 60, 1) * np.clip((n - t) / (.35 * SR), 0, 1) ** 2


def play():
    bank, out = samples(), np.zeros((2, N))
    for start, end, pitch, force in score():
        i = round(start * SR)
        x = strike(bank, pitch, force, end - start + .35)[:, :N - i]
        out[:, i:i + x.shape[1]] += x
    return out


def music():
    soft = np.zeros((2, N))
    for b, chord in enumerate(CHORDS):
        i = round(b * BAR * SR)
        p = pad(chord, BAR + (0 if b == 11 else 1.2))[:, :N - i]
        soft[:, i:i + p.shape[1]] += p
    return play(), soft


def db(x):
    return 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)


def level(x, target):
    """把最響的 1 秒調到 target dB。"""
    loud = max(db(x[:, i:i + SR]) for i in range(0, N - SR + 1, SR // 2))
    if loud < -90:
        sys.exit('有一層完全沒聲音')
    return x * 10 ** ((target - loud) / 20)


def layers():
    keys, soft = music()
    ring, chime = temple(), school()
    return {'wind': level(wind(), -35), 'city': level(city(), -31),
            'temple': level(ring + room(ring, 3.5, 80, 3000) * .6, -25),
            'school': level(band_pair(chime * .35 + room(chime, 2.2, 300, 3500)), -30),
            'keys': level(keys + room(keys, 2.6, 150, 5000) * .4, -20),
            'pad': level(soft + room(soft, 2.6, 150, 3000) * .3, -27)}


def band_pair(x):
    return np.stack([band(c, 250, 2800) for c in x])


def mix(parts):
    x = sum(parts.values())
    x = x * np.minimum(T / .8, 1) * np.clip((flight.END - T) / 1.4, 0, 1) ** 1.2
    x = np.stack([band(c, 28, 16000) for c in x])
    return x


if __name__ == '__main__':
    parts = layers()
    x = mix(parts)
    x *= 10 ** (-1.8 / 20) / np.abs(x).max()
    with wave.open(sys.argv[1], 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x.T * 32767).round().astype('<i2').tobytes())
    print('層別每 4 秒音量 dB  ' + ' '.join(f'{t:4d}s' for t in range(0, 41, 4)))
    for k, v in parts.items():
        print(f'{k:8s}            ' + ' '.join(f'{db(v[:, t * SR:(t + 1) * SR]):5.0f}' for t in range(0, 41, 4)))
