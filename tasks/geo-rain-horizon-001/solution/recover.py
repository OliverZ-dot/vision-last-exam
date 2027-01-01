"""Project the radar echo field onto bearings at hypothetical observers."""

import sys, json
from itertools import permutations
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.fft import rfft, irfft
from PIL import Image


def patches(im, q, thr, p):
    # Convert polar reflectivity to area-weighted rainfall proxies.
    v = (im - 80) / 2
    i, j = np.nonzero(v > thr)
    r = j * 0.5 + 2.25
    x, y = np.rint(
        np.array([np.sin(np.deg2rad(i * 0.5)), np.cos(np.deg2rad(i * 0.5))]) * r / q
    ).astype(int)
    d = int(320 / q)
    g = np.zeros((2 * d + 1, 2 * d + 1))
    np.add.at(g, (x + d, y + d), r * np.minimum(v[i, j] - thr, 60 - thr) ** p)
    x, y = np.nonzero(g > g.max() * 0.001)
    return (x - d) * q, (y - d) * q, g[x, y]


def profile(h, sigma, exponent):
    y = gaussian_filter1d(h, sigma, axis=1, mode="wrap") ** exponent
    y -= y.mean(1, keepdims=True)
    return rfft(y / np.maximum(np.linalg.norm(y, axis=1)[:, None], 1e-20), axis=1)


def project(g, xy):
    X, Y, W = g
    dx = X - xy[:, 0, None]
    dy = Y - xy[:, 1, None]
    a = (np.rad2deg(np.arctan2(dx, dy)) * 2) % 720
    # Convert cell area back to angular ray length by dividing by range.
    r = np.maximum(np.hypot(dx, dy), 10)
    w = (W / r) * (r < 300)
    i = a.astype(int)
    u = a - i

    def deposit(z, m):
        ix = z % 720 + np.arange(len(xy))[:, None] * 720
        return np.bincount(ix.ravel(), m.ravel(), minlength=len(xy) * 720).reshape(
            -1, 720
        )

    return deposit(i, w * (1 - u)) + deposit(i + 1, w * u)


def score(rm, sky, xy, thr=30, p=3, sigma=2, exponent=0.6, gate=3, q=3, control=False):
    v = (
        sky.sum(2)
        if control
        else sky @ np.clip(((np.arange(180) - 60) * 0.5 - gate) / 10, 0, 1) ** 0.55
    )
    f = profile(v, sigma, exponent)
    ref = np.stack([f.conj(), f], axis=1)
    val = np.zeros((len(xy), 2, 4, 4))
    idx = np.zeros_like(val, dtype=int)
    for j, im in enumerate(rm):
        g = patches(im, q, thr, p)
        for k in range(0, len(xy), 96):
            s = xy[k : k + 96]
            spec = profile(project(g, s), sigma, exponent)
            cc = irfft(spec[:, None, None, :] * ref[None, :, :, :], axis=-1).transpose(
                0, 2, 1, 3
            )
            val[k : k + 96, :, j] = cc.max(-1)
            idx[k : k + 96, :, j] = cc.argmax(-1)
    # Select a consistent bijection after maximizing each independent rotation.
    perms = np.array(list(permutations(range(4))))
    sums = val[:, :, np.arange(4), perms].mean(-1)
    return sums, idx, perms


def best(xy, sums, indices, pairs):
    i, s, k = np.unravel_index(sums.argmax(), sums.shape)
    main = np.flatnonzero(pairs[k] == 0)[0]
    a = indices[i, s, main, 0]
    other = np.linalg.norm(xy - xy[i], axis=1) > 24
    print(
        "winning correlation",
        float(sums.max()),
        "other pairing",
        float(np.delete(sums, k, axis=2).max()),
        "other site >24 km",
        float(sums[other].max()),
        file=sys.stderr,
    )
    return [int(xy[i, 0]), int(xy[i, 1]), int(a), 1 - 2 * int(s)]


def search(data, **kw):
    axis = np.arange(-280, 281, 5)
    xy = np.array(np.meshgrid(axis, axis)).reshape(2, -1).T
    xy = xy[np.linalg.norm(xy, axis=1) <= 280]
    sums, idx, pairs = score(*data, xy, **kw)
    print("coarse", best(xy, sums, idx, pairs), file=sys.stderr)
    seeds = []
    for i in np.argsort(-sums.max((1, 2))):
        if all(np.linalg.norm(xy[i] - v) > 16 for v in seeds):
            seeds.append(xy[i])
        if len(seeds) == 10:
            break
    axis = np.arange(-8, 9)
    local = np.array(np.meshgrid(axis, axis)).reshape(2, -1).T
    fine = np.unique(np.vstack([s + local for s in seeds]), axis=0)
    fine = fine[np.linalg.norm(fine, axis=1) <= 280]
    return best(fine, *score(*data, fine, **dict(kw, q=2)))


def read(folder):
    return [
        np.array(Image.open(folder / (s + ".png")), float).reshape(4, 720, -1)
        for s in ["map", "sky"]
    ]


if __name__ == "__main__":
    print(json.dumps(dict(site=search(read(Path(sys.argv[1]))))))
