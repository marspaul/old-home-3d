"""美食地圖騎車版用的貼圖，全部用程式畫（不抓外部素材）。回傳 {名字: (PIL 圖, 一張貼圖代表幾公尺寬, 幾公尺高)}。"""
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONTS = ['/System/Library/Fonts/PingFang.ttc', '/System/Library/Fonts/STHeiti Medium.ttc', '/Library/Fonts/Arial Unicode.ttf',
         '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc']


def font(size):
    for f in FONTS:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    raise SystemExit('找不到中文字型：macOS 內建的蘋方就可以，Linux 請裝文泉驛正黑（fonts-wqy-zenhei）')


def noise(w, h, scale, rnd):
    """幾層放大的亂數疊起來，0..1"""
    out = np.zeros((h, w))
    amp, tot = 1.0, 0
    for s in scale:
        a = rnd.random((max(2, h // s), max(2, w // s)))
        img = Image.fromarray((a * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += amp * np.asarray(img) / 255
        tot += amp; amp *= .55
    return out / tot


def tint(base, n, k):
    """顏色乘上雜訊"""
    c = np.array(base, float)[None, None, :] / 255
    return Image.fromarray((np.clip(c * (1 - k / 2 + k * n[..., None]), 0, 1) * 255).astype(np.uint8))


def asphalt(rnd):
    w = 512
    n = noise(w, w, [2, 8, 32, 128], rnd)
    img = tint((88, 88, 90), n, .35)
    a = np.asarray(img).astype(float)
    speck = rnd.random((w, w))
    a[speck > .985] *= 1.45; a[speck < .01] *= .6
    big = noise(w, w, [64, 128, 256], rnd)            # 補過的路面：深淺不同的大塊
    a *= (.88 + .24 * big)[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    for _ in range(3):                                # 細裂縫：淡、細、順著一個方向走
        x, y = (int(v) for v in rnd.integers(0, w, 2)); pts = [(x, y)]; ang = rnd.uniform(0, 6.28)
        for _ in range(9):
            ang += rnd.uniform(-.5, .5); x += int(14 * np.cos(ang)); y += int(14 * np.sin(ang)); pts.append((x, y))
        d.line(pts, fill=(70, 70, 72), width=1)
    return img


def concrete(rnd, base=(150, 146, 138)):
    w = 512
    n = noise(w, w, [2, 8, 32, 128], rnd)
    img = tint(base, n, .22)
    d = ImageDraw.Draw(img)
    for x in range(0, w, 170):   # 伸縮縫
        d.line([(x, 0), (x, w)], fill=tuple(int(c * .78) for c in base), width=2)
    return img


def pavers(rnd):
    """紅磚人行道"""
    w = 512; img = Image.new('RGB', (w, w)); d = ImageDraw.Draw(img)
    bw, bh = 64, 32
    for j in range(w // bh):
        off = (j % 2) * bw // 2
        for i in range(-1, w // bw + 1):
            c = rnd.integers(-18, 18)
            col = (150 + c, 82 + c // 2, 66 + c // 2)
            d.rectangle([i * bw + off + 2, j * bh + 2, i * bw + off + bw - 2, j * bh + bh - 2], fill=col)
    return img.filter(ImageFilter.GaussianBlur(.6))


def grass(rnd):
    w = 512
    n = noise(w, w, [2, 6, 24, 96], rnd)
    return tint((96, 128, 70), n, .45)


def tiles_wall(rnd, base, tw=8, th=4, grout=None):
    """二丁掛磁磚牆"""
    w, h = 512, 448
    n = noise(w, h, [4, 32, 160], rnd)
    img = tint(base, n, .18)
    d = ImageDraw.Draw(img)
    g = grout or tuple(int(c * .82) for c in base)
    for y in range(0, h, th * 2):
        d.line([(0, y), (w, y)], fill=g, width=1)
    for j, y in enumerate(range(0, h, th * 2)):
        for x in range((j % 2) * tw, w, tw * 2):
            d.line([(x, y), (x, y + th * 2)], fill=g, width=1)
    return img


def streaks(img, rnd, k=.25):
    """雨水留下的黑色垂直水痕"""
    a = np.asarray(img).astype(float); h, w, _ = a.shape
    col = noise(w, 1, [3, 12], rnd)[0]
    fall = np.linspace(1, .2, h)[:, None] ** 1.5
    m = np.clip((col - .55) * 3, 0, 1)[None, :] * fall * k
    a *= (1 - m[..., None])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def facade(rnd, base, kind):
    """一間一層：寬 3.6 公尺、高 3.2 公尺。窗、鐵窗、冷氣。"""
    img = tiles_wall(rnd, base)
    d = ImageDraw.Draw(img)
    x0, x1, y0, y1 = 70, 442, 110, 330
    if kind == 'wide':
        x0, x1 = 40, 472
    d.rectangle([x0 - 6, y0 - 6, x1 + 6, y1 + 8], fill=(180, 182, 184))          # 鋁框
    sky = rnd.integers(0, 30)
    d.rectangle([x0, y0, x1, y1], fill=(54 + sky, 66 + sky, 78 + sky))             # 玻璃
    mid = (x0 + x1) // 2
    d.line([(mid, y0), (mid, y1)], fill=(170, 172, 175), width=5)
    for i in range(3):                                                           # 窗簾
        if rnd.random() < .5:
            a = x0 + (x1 - x0) * i // 3
            d.rectangle([a + 4, y0 + 4, a + (x1 - x0) // 3 - 4, y1 - 4], fill=tuple(int(v) for v in rnd.integers(120, 220, 3)))
    if kind != 'new':                                                             # 鐵窗往外凸
        gx0, gx1, gy0, gy1 = x0 - 18, x1 + 18, y0 - 26, y1 + 22
        c = (60, 62, 64) if rnd.random() < .6 else (210, 210, 205)
        d.rectangle([gx0, gy0, gx1, gy1], outline=c, width=5)
        for x in range(gx0, gx1, 22):
            d.line([(x, gy0), (x, gy1)], fill=c, width=3)
        d.line([(gx0, (gy0 + gy1) // 2), (gx1, (gy0 + gy1) // 2)], fill=c, width=3)
    if rnd.random() < .7:                                                          # 窗型冷氣
        ax = rnd.integers(x0, x1 - 120)
        d.rectangle([ax, y1 + 30, ax + 120, y1 + 92], fill=(214, 212, 204), outline=(150, 150, 145), width=2)
        for y in range(y1 + 38, y1 + 88, 8):
            d.line([(ax + 8, y), (ax + 112, y)], fill=(160, 160, 156), width=2)
    d.rectangle([0, 0, 512, 10], fill=tuple(int(c * .7) for c in base))          # 樓板線
    return streaks(img, rnd)


def side_wall(rnd, base):
    """側牆：比正面暗、舊，偶爾一扇小窗"""
    base = tuple(int(c * .86) for c in base)
    img = tiles_wall(rnd, base, 12, 6)
    if rnd.random() < .5:
        d = ImageDraw.Draw(img); x = int(rnd.integers(60, 380))
        d.rectangle([x, 150, x + 70, 240], fill=(160, 162, 164)); d.rectangle([x + 6, 156, x + 64, 234], fill=(60, 70, 76))
    return streaks(img, rnd, .55)


SHOP_COL = [(196, 40, 34), (24, 74, 140), (30, 112, 70), (230, 180, 30), (230, 230, 225), (210, 100, 30), (40, 130, 140)]


def shopfront(rnd, kind):
    """一樓店面：寬 4 公尺、高 3.4 公尺。上面一條橫招牌的底色，招牌字另外貼。"""
    w, h = 512, 435
    img = Image.new('RGB', (w, h), (120, 118, 112)); d = ImageDraw.Draw(img)
    band = SHOP_COL[rnd.integers(len(SHOP_COL))]
    if kind == 'shutter':        # 拉下的鐵捲門
        d.rectangle([20, 100, w - 20, h], fill=(150, 152, 150))
        for y in range(100, h, 9):
            d.line([(20, y), (w - 20, y)], fill=(118, 120, 118), width=2)
        d.rectangle([20, 92, w - 20, 104], fill=(90, 90, 92))
    elif kind == 'open':         # 開著的店：裡面暗、亮燈、貨架
        d.rectangle([14, 96, w - 14, h], fill=(70, 62, 52))
        for y in (170, 250, 330):
            d.rectangle([40, y, w - 40, y + 10], fill=(150, 130, 100))
            for x in range(48, w - 48, 26):
                d.rectangle([x, y - rnd.integers(20, 50), x + 18, y], fill=tuple(int(v) for v in rnd.integers(80, 230, 3)))
        d.rectangle([14, 96, w - 14, 112], fill=(255, 246, 220))
    else:                        # 玻璃門
        d.rectangle([14, 96, w - 14, h], fill=(60, 74, 82))
        for x in (14, 180, 332, w - 14):
            d.rectangle([x - 5, 96, x + 5, h], fill=(190, 190, 192))
        d.rectangle([180, 120, 332, h], fill=(40, 52, 58))
    d.rectangle([0, 0, w, 92], fill=band)                                    # 招牌底
    d.rectangle([0, 86, w, 96], fill=tuple(int(c * .6) for c in band))
    d.rectangle([0, 0, 12, h], fill=(170, 165, 155)); d.rectangle([w - 12, 0, w, h], fill=(170, 165, 155))
    return img


def metal_roof(rnd, base):
    w = 512; img = Image.new('RGB', (w, w), base); d = ImageDraw.Draw(img)
    for x in range(0, w, 32):
        d.rectangle([x, 0, x + 10, w], fill=tuple(int(c * .82) for c in base))
    n = noise(w, w, [8, 64], rnd)
    a = np.asarray(img).astype(float) * (.9 + .2 * n[..., None])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def roof(rnd, base=(112, 110, 104)):
    """平屋頂：水泥、防水漆，邊上髒一點"""
    w = 512
    n = noise(w, w, [3, 12, 48], rnd)
    img = tint(base, n, .35)
    a = np.asarray(img).astype(float)
    dirt = noise(w, w, [16, 64], rnd)
    a *= (1 - .25 * np.clip((dirt - .5) * 3, 0, 1))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def ballast(rnd):
    w = 256
    n = noise(w, w, [1, 2, 6], rnd)
    return tint((120, 112, 100), n, .6)


GENERIC = ['藥局', '眼鏡', '銀樓', '電器行', '牙醫診所', '茶行', '五金', '布行', '鐘錶', '書局', '中醫', '冷飲', '早餐', '服飾', '當舖', '自助餐', '餅舖', '香舖', '診所', '照相']


def sign_texture(shops, rnd):
    """招牌合在一張 2048 見方的圖：上半是直立招牌（128×512，16 欄×2 列），下半是橫招牌（512×128，4 欄×8 列）。
    回傳圖和每塊招牌在圖上的範圍 {'v': [...], 'h': [...]}，範圍是 (u0, v0, u1, v1)，v 從下往上。"""
    S = 2048
    img = Image.new('RGB', (S, S), (200, 200, 200)); d = ImageDraw.Draw(img)
    v_cells, h_cells = [], []
    names = [(s['name'], True) for s in shops] + [(g, False) for g in GENERIC]
    for i, (text, food) in enumerate(names[:32]):
        c, r = i % 16, i // 16
        x0, y0 = c * 128, r * 512
        bg = (178, 24, 28) if food else SHOP_COL[i % len(SHOP_COL)]
        fg = (255, 226, 70) if food else ((255, 255, 255) if sum(bg) < 500 else (178, 24, 28))
        d.rectangle([x0, y0, x0 + 127, y0 + 511], fill=bg)
        d.rectangle([x0 + 5, y0 + 5, x0 + 122, y0 + 506], outline=fg if food else (255, 255, 255), width=4)
        chars = list(text.replace('彰化', '') if food and len(text) > 7 else text)
        size = min(100, int(470 / max(len(chars), 3)))
        f = font(size)
        top = y0 + (512 - size * len(chars)) // 2
        for k, ch in enumerate(chars):
            bb = d.textbbox((0, 0), ch, font=f)
            d.text((x0 + 64 - (bb[0] + bb[2]) / 2, top + k * size - bb[1] + (size - (bb[3] - bb[1])) / 2), ch, font=f, fill=fg)
        v_cells.append((x0 / S, 1 - (y0 + 512) / S, (x0 + 128) / S, 1 - y0 / S))
    for i, (text, food) in enumerate(names[:32]):
        c, r = i % 4, i // 4
        x0, y0 = c * 512, 1024 + r * 128
        bg = (178, 24, 28) if food else SHOP_COL[(i + 3) % len(SHOP_COL)]
        fg = (255, 236, 120) if food else ((255, 255, 255) if sum(bg) < 500 else (30, 30, 30))
        d.rectangle([x0, y0, x0 + 511, y0 + 127], fill=bg)
        size = min(96, int(470 / max(len(text), 2)))
        f = font(size)
        bb = d.textbbox((0, 0), text, font=f)
        d.text((x0 + 256 - (bb[0] + bb[2]) / 2, y0 + 64 - (bb[1] + bb[3]) / 2), text, font=f, fill=fg)
        h_cells.append((x0 / S, 1 - (y0 + 128) / S, (x0 + 512) / S, 1 - y0 / S))
    return img, {'v': v_cells, 'h': h_cells, 'food': len(shops)}


def stamp(rnd):
    """店門口地上的黃色圓圈"""
    w = 256; img = Image.new('RGB', (w, w), (230, 180, 20)); d = ImageDraw.Draw(img)
    d.ellipse([10, 10, w - 10, w - 10], outline=(255, 255, 255), width=14)
    return img


def tile_floor(rnd):
    """騎樓外面的地磚：30 公分見方的灰白磁磚，有點髒"""
    w = 512; img = Image.new('RGB', (w, w), (150, 146, 140)); d = ImageDraw.Draw(img)
    s = 512 // 6
    for j in range(6):
        for i in range(6):
            c = int(rnd.integers(-14, 14))
            d.rectangle([i * s + 2, j * s + 2, i * s + s - 2, j * s + s - 2], fill=(178 + c, 174 + c, 166 + c))
    n = noise(w, w, [8, 64], rnd)
    a = np.asarray(img).astype(float) * (.86 + .22 * n[..., None])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def gutter(rnd):
    """路邊的水泥邊：比路面淺、有髒污和裂縫"""
    w = 512; img = tint((132, 130, 124), noise(w, w, [2, 8, 32, 128], rnd), .4); d = ImageDraw.Draw(img)
    for _ in range(6):
        x, y = rnd.integers(0, w, 2)
        d.line([(int(x), int(y)), (int(x + rnd.integers(-80, 80)), int(y + rnd.integers(-80, 80)))], fill=(90, 88, 84), width=2)
    return img


def awning_tex(rnd, base, kind):
    """遮雨棚：浪板（有條紋）"""
    w = 256; img = Image.new('RGB', (w, w), base); d = ImageDraw.Draw(img)
    for x in range(0, w, 16):
        d.rectangle([x, 0, x + 6, w], fill=tuple(int(c * .8) for c in base))
    if kind == 'rust':
        n = noise(w, w, [4, 16], rnd)
        a = np.asarray(img).astype(float); rust = np.array([120, 64, 40], float)
        m = np.clip((n - .45) * 3, 0, 1)[..., None]; a = a * (1 - m) + rust * m
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return img


def make_all(shops, seed=7):
    rnd = np.random.default_rng(seed)
    T = {
        'asphalt': (asphalt(rnd), 4.0, 4.0),
        'concrete': (concrete(rnd), 6.0, 6.0),
        'ground': (concrete(rnd, (138, 134, 124)), 8.0, 8.0),
        'pavers': (pavers(rnd), 2.0, 2.0),
        'grass': (grass(rnd), 6.0, 6.0),
        'ballast': (ballast(rnd), 2.0, 2.0),
        'tile': (tile_floor(rnd), 1.8, 1.8), 'gutter': (gutter(rnd), .4, 4.0),
        'awning_0': (awning_tex(rnd, (64, 140, 100), ''), 2, 2), 'awning_1': (awning_tex(rnd, (60, 100, 170), ''), 2, 2),
        'awning_2': (awning_tex(rnd, (214, 214, 206), ''), 2, 2), 'awning_3': (awning_tex(rnd, (150, 150, 146), 'rust'), 2, 2),
        'roof': (roof(rnd), 5.0, 5.0),
        'roof_green': (roof(rnd, (78, 110, 92)), 5.0, 5.0),
        'roof_red': (roof(rnd, (128, 74, 62)), 5.0, 5.0),
        'roof_dark': (roof(rnd, (82, 82, 80)), 5.0, 5.0),
        'roof_metal_blue': (metal_roof(rnd, (70, 110, 150)), 4.0, 4.0),
        'roof_metal_white': (metal_roof(rnd, (200, 200, 196)), 4.0, 4.0),
        'roof_tile_red': (metal_roof(rnd, (160, 70, 50)), 2.0, 2.0),
    }
    walls = [(222, 210, 186), (236, 234, 226), (178, 172, 160), (168, 98, 80), (206, 196, 170), (150, 164, 170), (226, 214, 198), (196, 186, 150)]
    for i, b in enumerate(walls):
        T[f'facade_{i}'] = (facade(rnd, b, ('old', 'old', 'wide', 'old', 'new', 'new', 'old', 'wide')[i]), 3.6, 3.2)
        T[f'side_{i}'] = (side_wall(rnd, b), 3.6, 3.2)
    for i, k in enumerate(('shutter', 'open', 'glass', 'shutter', 'open', 'open')):
        T[f'shop_{i}'] = (shopfront(rnd, k), 4.0, 3.4)
    T['signs'] = sign_texture(shops, rnd)
    T['stamp'] = (stamp(rnd), 1, 1)
    return T, walls
