"""Separate two range maps using cloud-resistant occultation geometry."""

import numpy as np
import sys, json
from PIL import Image
from pathlib import Path
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter


def pred(x, y, w, ann):
    t = np.arange(6)[:, None] - 2.5
    u, v, du, dv, a, b, r, p = w
    dx = x - u - du * t
    dy = y - v - dv * t
    D = (dx + a * dy) ** 2 + (b * dy) ** 2
    # Annular core has a finite light floor. Totality has a dark interior.
    if ann:
        A = (p / 4) * np.log(r**4 + D**2)
    else:
        A = p * np.log(np.maximum(np.sqrt(D) - r, 5))
    return np.ptp(A, axis=0)


def answer(w):
    a, b = w[:8], w[8:]
    I = np.column_stack([a[2:4], -b[2:4]])
    x = a[:2] + a[2:4] * np.linalg.solve(I, b[:2] - a[:2])[0]
    return np.r_[x, [np.rad2deg(np.arctan2(*r[2:4][::-1])) % 180 for r in (a, b)]]


def seeds(img):
    # seek opposite lobes in directional sectors about the blind square
    row, col = np.indices(img.shape) * 8 + 3.5
    phi = np.rad2deg(np.arctan2(row - 500, col - 500)) % 180
    h = gaussian_filter(np.nan_to_num(abs(img)), 2)

    def start(z, ann):
        dist = abs((phi - z + 90) % 180 - 90)
        w = (np.maximum(h - 0.35, 0) * np.maximum(1 - (dist / 41) ** 2, 0)) ** 2
        x, y = np.array([np.average(u, weights=w) for u in [col, row]])
        return np.r_[
            0.4 * x + 300,
            0.4 * y + 300,
            100 * np.cos(np.deg2rad(z)),
            100 * np.sin(np.deg2rad(z)),
            0.0,
            1.0,
            85 if ann else 40,
            1.0,
        ]

    for a in range(0, 180, 15):
        yield np.r_[start(a, True), start(a + 90, False)]


def estimate(im, scale=0.10):
    def run(w, stride, scale, n):
        yy, xx = np.indices(im.shape)
        y, x = np.where(np.isfinite(im) & (yy % stride == 0) & (xx % stride == 0))
        obs = im[y, x]
        x = x * 8 + 3.5
        y = y * 8 + 3.5
        lim = [
            (0, 1000),
            (0, 1000),
            (-160, 160),
            (-160, 160),
            (-0.6, 0.6),
            (0.6, 1.6),
            (30, 150),
            (0.45, 1.8),
        ]
        lim = lim + lim[:6] + [(12, 85), (0.4, 1.8)]

        def err(w):
            return abs(pred(x, y, w[:8], True) - pred(x, y, w[8:], False)) - obs

        f = least_squares(
            err, w, bounds=np.array(lim).T, loss="cauchy", f_scale=scale, max_nfev=n
        )
        return f.cost, f.x

    fits = [run(w, 4, 0.30, 65) for w in seeds(im)]
    # Opposite axes are equivalent, swapping the types of eclipse is not.
    # Keep all distinct coarse assignments, then refine at higher resolution.
    kept = []
    for cost, w in sorted(fits, key=lambda f: f[0]):
        ang = answer(w)[2:]
        if all(max(abs((ang - answer(u)[2:] + 90) % 180 - 90)) > 12 for u in kept):
            kept.append(w)
    results = []
    for w in kept[:4]:
        _, t = run(w, 2, 0.20, 60)
        cost, z = run(t, 1, scale, 70)
        print(
            "robust cost and geometry",
            round(cost, 4),
            answer(z).round(2),
            file=sys.stderr,
        )
        results.append((cost, z))
    return min(results, key=lambda el: el[0])[1]


def read(root):
    raw = np.array(Image.open(root / "contrast.png"), float)
    return np.where(raw > 0, (raw - 32768) / 4096, np.nan)


if __name__ == "__main__":
    result = np.rint(answer(estimate(read(Path(sys.argv[1]))))).astype(int)
    result[2:] %= 180
    print(json.dumps(dict(crossing=result.tolist())))
