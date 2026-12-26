"""騎車版配樂：空拍版那段真鋼琴（Salamander Grand Piano，Alexander Holm，CC-BY 3.0），去掉風聲和鐘聲，做成可循環的 mp3。"""
import os
import subprocess
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'film'), os.path.join(HERE, '..', 'blender')]
import numpy as np  # noqa: E402
import sound  # noqa: E402

keys, soft = sound.music()
x = sound.level(keys + sound.room(keys, 2.6, 150, 5000) * .4, -20) + sound.level(soft + sound.room(soft, 2.6, 150, 3000) * .3, -28)
x = x * np.clip((sound.flight.END - sound.T) / 2.5, 0, 1)
x *= .7 / np.abs(x).max()
raw = sys.argv[1] + '.wav'
with wave.open(raw, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(sound.SR)
    w.writeframes((x.T * 32767).round().astype('<i2').tobytes())
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', raw, '-b:a', '128k', sys.argv[1]], check=True)
os.remove(raw)
