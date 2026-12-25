"""程式產生的無縫貼圖：全部是中性灰階，顏色由材質的 tint 決定。沒有使用任何照片。"""
import numpy as np
import bpy

rng = np.random.default_rng(7)


def noise(n, lo, hi, sx=1.0, sy=1.0):
    fy = np.fft.fftfreq(n)[:, None] * n * sy
    fx = np.fft.fftfreq(n)[None, :] * n * sx
    f = np.hypot(fx, fy)
    mask = (f >= lo) & (f <= hi)
    spec = np.fft.fft2(rng.standard_normal((n, n))) * mask / np.maximum(f, 1)
    v = np.real(np.fft.ifft2(spec))
    return v / (v.std() + 1e-9)


def normal_from(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.dstack([-dx, -dy, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def grid(n, nx, ny, gap, offset_rows=False):
    y, x = np.mgrid[0:n, 0:n] / n
    row = np.floor(y * ny)
    u = x * nx + (0.5 * (row % 2) if offset_rows else 0)
    fx, fy = u % 1, (y * ny) % 1
    gx, gy = gap * nx, gap * ny
    face = np.minimum(np.minimum(fx, 1 - fx) / gx, np.minimum(fy, 1 - fy) / gy)
    face = np.clip(face, 0, 1)
    ids = (np.floor(u) % nx) + row * nx
    shade = rng.uniform(-1, 1, nx * ny + nx)[ids.astype(int)]
    return face, shade


def rgb(v, tint=(1, 1, 1)):
    return np.clip(v, 0, 1)[..., None] * np.array(tint)


def grime(n=1024):
    """老家女兒牆的水漬。一張剛好一層樓高（3.3 公尺），所以髒污能對準壓頂、孔洞和下緣。"""
    y = (np.arange(n) + .5) / n
    h = ((y + .0545) % 1) / .315  # 0 = 女兒牆下緣，1 = 上緣
    x = np.arange(n)
    stain = np.zeros((n, n))
    for i in range(420):
        top = rng.choice([1.02, 1.02, .62, .3])
        ln = rng.uniform(.15, 1.0) * (1.0 if top > .6 else .35)
        w, s = rng.uniform(1.5, 13), rng.uniform(.02, .13)
        d = np.abs((x - rng.uniform(0, n) + n / 2) % n - n / 2)
        col = np.exp(-(d / w) ** 2)
        row = np.where((h < top) & (h > top - ln), ((h - top + ln) / ln) ** .6, 0)
        stain += s * np.outer(row, col)
    edge = np.outer(np.clip(1 - h / .16, 0, 1), .22 + .09 * np.clip(noise(n, 3, 40)[0], -1.5, 1.5))
    stain += edge + np.outer(np.where(h > 1, .16, 0), np.ones(n))
    stain = np.clip(stain * (1 + .18 * noise(n, 8, 90)), 0, .62)
    base = .9 + .03 * noise(n, 1, 9) + .035 * noise(n, 40, 400)
    return np.clip(base[..., None] * (1 - stain[..., None] * np.array([.93, 1.0, 1.1])), 0, 1)


def make_all():
    n = 512
    out = {}
    blot, fine = noise(1024, 1, 9), noise(1024, 40, 400)
    streak = noise(1024, 6, 120, 1.0, 14.0)
    c = 0.85 + 0.032 * blot + 0.03 * fine + 0.042 * np.minimum(streak, 0.3)
    out['concrete'] = (rgb(c), normal_from(fine, 0.10))
    g = 0.86 + 0.028 * noise(1024, 1, 10) + 0.035 * noise(1024, 60, 450)
    out['ground'] = (rgb(g), normal_from(noise(1024, 60, 400), 0.08))
    p = 0.92 + 0.02 * noise(n, 1, 7) + 0.012 * noise(n, 40, 200) + 0.022 * np.minimum(noise(n, 3, 60, 1, 12), 0.3)
    out['plaster'] = (rgb(p), normal_from(noise(n, 30, 200), 0.05))
    f, s = grid(n, 10, 10, 0.007)
    t = (0.93 + 0.025 * s) * f + 0.36 * (1 - f) - 0.03 * np.maximum(noise(n, 1, 6), 0)
    out['tile'] = (rgb(t), normal_from(f, 0.7))
    f, s = grid(n, 6, 20, 0.006, True)
    t = (0.82 + 0.10 * s) * f + 0.50 * (1 - f)
    out['tile_brown'] = (rgb(t), normal_from(f, 0.6))
    f, s = grid(n, 4, 24, 0.005, True)
    t = (0.86 + 0.07 * s) * f + 0.56 * (1 - f)
    out['tile_long'] = (rgb(t), normal_from(f, 0.6))
    # 細長橫磚：一塊約 32x6 公分，黑縫
    f, s = grid(n, 5, 26, 0.004)
    t = (0.90 + 0.05 * s) * f + 0.22 * (1 - f)
    out['tile_line'] = (rgb(t), normal_from(f, 0.6))
    f, s = grid(n, 4, 14, 0.009, True)
    t = ((0.80 + 0.13 * s + 0.04 * noise(n, 30, 200)) * f)[..., None] * np.array([1, 1, 1]) + (1 - f)[..., None] * np.array([1.0, 1.0, 1.0]) * 0.95
    out['brick'] = (np.clip(t, 0, 1), normal_from(f, 0.8))
    x = np.linspace(0, 1, n, endpoint=False)[None, :].repeat(n, 0)
    h = np.clip(np.sin(x * 2 * np.pi * 6) * 1.8, -1, 1)
    c = 0.86 + 0.05 * h + 0.03 * noise(n, 1, 8) + 0.03 * np.minimum(noise(n, 4, 80, 1, 12), 0)
    # 浪板：每 30 公分一道窄稜，稜的一側有陰影
    u = (x * 6) % 1
    rib = np.clip(np.minimum(u, .26 - u) / .05, 0, 1)
    c = 0.9 + 0.02 * noise(n, 1, 8) + 0.03 * np.minimum(noise(n, 4, 80, 1, 12), 0) - .26 * ((u > .2) & (u < .27)) - .08 * ((u >= .27) & (u < .33)) + .06 * (u < .05)
    out['corrugated'] = (rgb(c), normal_from(rib, 1.1))
    a = 0.82 + 0.026 * noise(1024, 1, 8) + 0.09 * noise(1024, 120, 500)
    out['asphalt'] = (rgb(a), normal_from(noise(1024, 100, 500), 0.12))
    r = np.clip(0.5 + 0.35 * noise(n, 2, 30) + 0.1 * noise(n, 60, 250), 0, 1)
    rust = (1 - r)[..., None] * np.array([0.62, 0.60, 0.56]) + r[..., None] * np.array([0.50, 0.25, 0.13])
    out['rust'] = (np.clip(rust, 0, 1), normal_from(h, 1.2))
    lv = 0.78 + 0.16 * noise(n, 14, 90) + 0.05 * noise(n, 2, 8)
    out['leaf'] = (rgb(lv), normal_from(noise(n, 14, 60), 0.35))
    slat = (np.linspace(0, 1, n, endpoint=False)[:, None].repeat(n, 1) * 12) % 1
    sh = 0.78 + 0.18 * np.sin(slat * np.pi)
    out['shutter'] = (rgb(sh), normal_from(np.sin(slat * np.pi), 0.8))
    out['grime'] = (grime(), normal_from(fine, 0.10))
    q = np.clip(.3 * noise(n, 2, 14) + .1 * noise(n, 40, 220) - .22, 0, 1)[..., None]
    out['rust_light'] = (np.clip((1 - q) * .94 + q * np.array([.62, .34, .18]), 0, 1), normal_from(h, 1.2))
    images = {}
    for key, (col, nrm) in out.items():
        images[key] = (to_image(f't_{key}', col, True), to_image(f'n_{key}', nrm, False))
    return images


def to_image(name, arr, srgb):
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = arr
    img.pixels.foreach_set(px.ravel())
    img.update()
    img.pack()
    return img
