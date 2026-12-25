"""找壞格：全黑、局部黑塊、跟前後格差太多。用法：python check_frames.py 資料夾 [起始格]"""
import os
import subprocess
import sys

import numpy as np

folder, start = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0
names = sorted(int(f[:5]) for f in os.listdir(folder) if len(f) == 9 and f.endswith('.png') and int(f[:5]) >= start)
W, H = 192, 108
prev, bad, diffs = None, [], []
groups = np.split(np.array(names), np.where(np.diff(names) != 1)[0] + 1)
for g in groups:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-start_number', str(g[0]), '-i', f'{folder}/%05d.png', '-frames:v', str(len(g)), '-vf', f'scale={W}:{H}:flags=area', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(float)
    assert len(x) == len(g), '有檔案讀不出來'
    b = x.reshape(len(x), 9, 12, 16, 12).mean((2, 4))  # 9x16 塊
    dark = (b < 6).sum((1, 2))
    d = np.r_[0, np.abs(np.diff(x, axis=0)).mean((1, 2))]
    jump = [i for i in range(1, len(d)) if d[i] > 8 and d[i] > 2.2 * np.median(d[max(1, i - 4):i + 5])]
    bad += [(int(g[i]), '黑塊', int(dark[i])) for i in np.where(dark > 0)[0]] + [(int(g[i]), '突變', round(d[i], 1)) for i in jump]
print('檢查', len(names), '格，可疑', len(bad)); print(*bad[:40], sep='\n')
