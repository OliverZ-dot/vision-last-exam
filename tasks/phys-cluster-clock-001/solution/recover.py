"""Integrated photometry, paired-term searches and detector residual comparison."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import json
import sys
from functools import partial
from pathlib import Path

from scipy.ndimage import gaussian_filter, shift
from scipy.optimize import minimize_scalar
from scipy.special import softmax

print = partial(print, file=sys.stderr)
folder = Path(sys.argv[1])
import numpy as np
import scipy.linalg as la
from PIL import Image

r = (
    np.array([np.array(Image.open(folder / f"log0{i}.png")) for i in range(2)])
    .reshape(2, 8, 56, 8, 56)
    .transpose(0, 1, 3, 2, 4)
    .reshape(128, -1)
    .astype(float)
)
t = np.arange(len(r)) * 7 + 3
t = t[r.sum(1) > 0]
r = r[r.sum(1) > 0]
y = np.array(Image.open(folder / "stack.png")).astype(float).reshape(-1)
m = r.mean(0)
z = r - m
w = y - m
np.set_printoptions(precision=3, suppress=True, linewidth=150)

u, d, v = la.svd(z, full_matrices=False)
# Remove the leading camera modes for the initial period estimate.
x = z - z @ v[:9].T @ v[:9]
I, J = np.indices((56, 56)).reshape(2, -1)

good = np.where(x.std(0) < 0.85 * np.sqrt(m / 1000))[0]
q, dd, _ = la.svd(z[:, good] / np.sqrt(m[None, good] / 1000), full_matrices=False)
Q = la.orth(np.column_stack((np.ones(len(t)), q[:, :8], u[:, :4], t)))
pscale = np.sqrt((m + 400) / 1400)


def project(a):
    return a - Q @ (Q.T @ a)


X = project(z)
times = np.arange(673, 1301)
freqs = np.arange(0.015, 0.080, 0.00012)
periodogram = np.exp(2j * np.pi * np.outer(freqs, t))
H = 8
harm = np.arange(1, H + 1)


def design(f, steps=t, window=True):
    freq = harm * f
    amp = np.sinc(7 * freq) / np.sinc(freq) if window else 1.0
    y = amp * np.exp(2j * np.pi * np.outer(steps - 320, freq))
    return np.column_stack([y.real, y.imag])


def fit_coeff(f, a, err=0.08):
    D = project(design(f))
    reg = np.tile((err * harm**1.55) ** 2, 2)
    c = la.solve(D.T @ D + np.diag(reg), D.T @ a, assume_a="pos")
    return -np.dot(D @ c, a), c


def center(v):
    k = np.argmax(v)
    return k // 56, k % 56


class Star:
    def __init__(self, f, k):
        self.i, self.j = i, j = divmod(int(k), 56)
        self.f = f
        self.pixels = p = np.flatnonzero((abs(I - i) <= 2) & (abs(J - j) <= 2))
        self.v = (p == k).astype(float)
        self.ref = np.zeros(len(t))

    def refine(self, R, rep=2):
        v = self.v
        p = self.pixels
        f = self.f
        scale = pscale[p]
        B = R[:, p] + np.outer(self.ref, v)
        for it in range(rep):
            a = B @ (v / scale**2) / ((v / scale) @ (v / scale))
            err = np.clip(1.1 / np.linalg.norm(v / scale) / np.std(a), 0.03, 0.27)
            f = minimize_scalar(
                lambda x: fit_coeff(x, a, err)[0],
                method="bounded",
                bounds=(f - 0.00016, f + 0.00016),
                options={"xatol": 1e-8},
            ).x
            _, c = fit_coeff(f, a, err)
            ref = project(design(f)) @ c
            v = ref @ B / (ref @ ref)
            v = np.maximum(v, 0.0)
            mx = v.max()
            v /= mx
            ref *= mx
            c *= mx
        self.f, self.ref, self.c, self.v = f, ref, c, v
        self.err = (a * mx - ref).std()
        R[:, p] = B - np.outer(ref, v)

    def spatial(self):
        s = np.zeros(m.shape)
        s[self.pixels] = self.v
        return s

    def info(self):
        return "%2d %2d  %6.3f %5.2f %5.2f %5.2f %5.2f" % (
            self.i,
            self.j,
            1 / self.f,
            self.ref.std(),
            self.err,
            self.err / self.ref.std(),
            np.linalg.norm(self.c[2:H]) / np.linalg.norm(self.c),
        )


def find_stars():
    stars = []
    R = X.copy()
    S = periodogram @ R
    for i in range(230):
        h, k = np.unravel_index(np.abs(S).argmax(), S.shape)
        amp = abs(S[h, k]) * 2 / len(t)
        if amp < 3:
            break
        st = Star(freqs[h], k)
        st.refine(R, rep=3)
        S[:, st.pixels] = periodogram @ R[:, st.pixels]
        stars.append(st)
        if len(stars) in [30, 60, 80, 100, 130, 160, 190, 220]:
            for st in stars:
                st.refine(R, rep=1)
            S = periodogram @ R
    for _ in range(3):
        for st in stars:
            st.refine(R, rep=1)
    return stars, R


stars, R = find_stars()
print("Extracted periodic components", len(stars))
P = np.stack([st.spatial() for st in stars])
C = np.stack([design(st.f) @ st.c for st in stars])
F = np.stack([design(st.f, times, False) @ st.c for st in stars])
E = np.array([st.err for st in stars])
L = np.array([1 / st.f for st in stars])
use = (E < 4.5) & (E < 0.45 * C.std(1))
P, C, F, E, L = [a[use] for a in [P, C, F, E, L]]
ix = np.array([center(a) for a in P])
z0 = r - C.T @ P
m0 = z0.mean(0)
z0 = z0 - m0
w0 = y - m0
Fstd = F.std(1)


def fitB(A, scale=pscale, s=1.5, iter=10):
    wt = 1.0 / scale
    for it in range(iter):
        B = A * wt
        b = la.lstsq(B.T, w0 * wt)[0]
        res = w0 - b @ A
        wt = (1 + abs(res / scale / s) ** 2) ** (-0.48) / scale
    return res, b


D = np.gradient(m0.reshape(56, 56))
D = np.stack([np.ones(len(m)), I, J, m0, D[0].ravel(), D[1].ravel()])
q0, d0, v0 = la.svd(z0, full_matrices=False)
import time


def search(A, obs, top=20000):
    start = time.time()
    H = (A.T @ A).astype(np.float32)
    q = (np.diag(H) - 2 * (obs @ A)).astype(np.float32)
    G = 2 * H
    G[np.tri(len(q), k=47, dtype=bool)] = np.inf
    n = len(q)
    result = []
    for j in range(48, n - 96):
        a = np.arange(j - 47)
        b = G[: j - 47] + q + G[j]
        b0 = G[: j - 47, j] + q[: j - 47] + q[j]
        k = j + 48
        M = G[k : n - 48, k + 48 :]
        candidates = b[:, k + 48 :]
        tmp = np.empty((len(a), n - 48 - k), np.float32)
        ids = np.empty_like(tmp, np.uint16)
        for i in a:
            p = M + candidates[i]
            l = p.argmin(axis=1)
            tmp[i] = p[np.arange(len(l)), l] + b[i, k : n - 48] + b0[i]
            ids[i] = l + k + 48
        chosen = tmp.ravel().argpartition(min(top // 40, len(tmp.ravel()) - 1))[
            : top // 40
        ]
        ii, kk = np.unravel_index(chosen, tmp.shape)
        result.append(
            np.column_stack([tmp[ii, kk], ii, np.full_like(ii, j), kk + k, ids[ii, kk]])
        )
    res = np.concatenate(result)
    res = res[res[:, 0].argsort()[:top]]
    print(time.time() - start)
    res[:, 0] += obs @ obs
    res[:, 1:] += 673
    return res


def show(res, n=15):
    seen = []
    for loss, *cand in res:
        cand = np.array(cand, dtype=int)
        if any(np.max(abs(cand - c)) < 5 for c in seen):
            continue
        print("%6.3f" % loss, cand)
        seen.append(cand)
        if len(seen) >= n:
            break


def estimate(k=6, op=0):
    cont = P * Fstd[:, None] * 0.5
    scale = np.sqrt(pscale**2 * 1.2**2 + (m0 * 0.0007) ** 2)
    D2 = np.vstack([D, v0[:k]])
    if op:

        def shift(img, i, j):
            return np.roll(img.reshape(56, 56), [i, j], axis=(0, 1)).ravel()

        D2 = np.vstack(
            [D[:4], v0[:k]]
            + [shift(m0, i, j) for i in range(-2, 3) for j in range(-2, 3) if i or j]
        )
    R, b = fitB(D2, scale=np.sqrt(scale**2 + (cont**2).sum(0)), s=1.4, iter=15)
    res = R.copy()
    val = np.zeros(len(F))
    err = np.zeros(len(F))
    ref = np.linspace(-4, 5, 141)
    for it in range(3):
        for ix, p in enumerate(P):
            a = res + p * val[ix]
            pix = np.where(p > 0.09)
            s = scale[pix]
            grid = ref * Fstd[ix] / 2
            delta = (a[pix] - grid[:, None] * p[pix]) / s
            objective = (np.log1p((delta / 1.85) ** 2)).sum(1) * 0.75
            prob = softmax(-objective - ref**2 / 2)
            obs = prob @ ref
            ex = max(0.01, prob @ (ref - obs) ** 2)
            new = obs * Fstd[ix] / 2
            val[ix] = new
            err[ix] = min(1.0, np.sqrt(ex))
            res = a - new * p
    # convert posterior mean back to estimate
    var = np.minimum(err**2, 0.8)
    bias = val / (1 - var)
    std = np.sqrt((Fstd / 2) ** 2 * var / (1 - var) + E**2 * 0.81 + (0.115 * Fstd) ** 2)
    return bias, std, R, res


# Global pass one uses blended source photometry.
intensities, errors, _, _ = estimate()
first = search(F / (errors[:, None] * 4), intensities / errors)


def score(C, k=9, op=2, rob=2):
    idx = C - 673
    sig = np.sqrt((pscale * 0.90) ** 2 + (m0 * 0.0004) ** 2)
    grd = np.hypot(D[-1], D[-2])
    contam = np.linalg.norm(q0[:, 3:12].T @ z0, axis=0)
    disp = np.hypot(m0 * 0.00035, grd * 0.003)
    sig = np.hypot(sig, np.hypot(0.046 * contam, disp))
    D2 = np.vstack([D, v0[:k]])
    if op:

        def roller(img, i, j):
            return np.roll(img.reshape(56, 56), [i, j], axis=(0, 1)).ravel()

        D2 = np.vstack(
            [D[:4], v0[:k]]
            + [
                roller(m0, i, j)
                for i in range(-op, op + 1)
                for j in range(-op, op + 1)
                if i or j
            ]
        )
    P2 = shift(P.reshape(-1, 56, 56), [0, -0.04, 0.022], mode="nearest").reshape(
        P.shape
    )
    pred = F[:, idx].mean(2)
    W = w0 - pred.T @ P2
    # predictive error dominated by shape and uncertainty near sharp maxima
    amp = Fstd * 0.045
    slope = np.gradient(F, axis=1)
    slope_error = (slope[:, idx] ** 2).sum(2) * (0.11 + E[:, None] * 0.18) ** 2 / 16
    var = slope_error + amp[:, None] ** 2 + E[:, None] ** 2
    S = np.sqrt(sig**2 + var.T @ P2**2)
    M = W.mean(0)
    scale = S.mean(0)
    weights = 1.0 / scale
    for j in range(18):
        b = la.lstsq((D2 * weights).T, M * weights)[0]
        e = M - b @ D2
        weights = (1 + abs(e / scale / rob) ** 2) ** (-0.56) / scale
    B = D2 * weights
    adj = ((W * weights) @ la.pinv(B)) @ D2
    err = W - adj
    # contamination can be locally high
    c = np.maximum(0, np.abs(e) - scale * 1.5).reshape(56, 56)
    c0 = gaussian_filter(c, 1).ravel()
    c0 = np.maximum(c0 * 0.7 - c.ravel() * 0.12, 0)
    S = np.hypot(S, c0)
    pen = 1.5 * np.log1p((err / S / rob) ** 2) + np.log(S)
    return pen.sum(1), pen, err, S, adj


# The small spatial offset is a fixed nuisance estimate from a shorter-exposure pilot.
def alternate_search():
    sig = np.sqrt((pscale * 0.90) ** 2 + (m0 * 0.0004) ** 2)
    grd = np.hypot(D[-1], D[-2])
    contam = np.linalg.norm(q0[:, 3:12].T @ z0, axis=0)
    disp = np.hypot(m0 * 0.00035, grd * 0.003)
    sig = np.hypot(sig, np.hypot(0.046 * contam, disp))

    def roller(img, i, j):
        return np.roll(img.reshape(56, 56), [i, j], axis=(0, 1)).ravel()

    D2 = np.vstack(
        [D[:4], v0[:10]]
        + [roller(m0, i, j) for i in range(-2, 3) for j in range(-2, 3) if i or j]
    )
    P2 = shift(P.reshape(-1, 56, 56), [0, -0.04, 0.022], mode="nearest").reshape(
        P.shape
    )
    var = (Fstd * 0.095) ** 2 + E**2
    sig = np.sqrt(sig**2 + var @ P2**2)
    V = np.sqrt(sig**2 + (Fstd**2) @ P2**2 * 0.25)
    R, b = fitB(D2, V, 1.6)
    c = np.maximum(0, np.abs(R) - V * 1.5).reshape(56, 56)
    c0 = gaussian_filter(c, 1).ravel()
    c0 = np.maximum(c0 * 0.7 - c.ravel() * 0.12, 0)
    sig = np.hypot(sig, c0)
    level = np.sqrt(sig**2 + (Fstd**2) @ P2**2 * 0.25)
    final = sig * (1 + (R / level / 2) ** 2) ** 0.85
    model = P2.T @ F / 4
    return search(model / final[:, None], R / final)


# Second global pass scores detector pixels directly.
if __name__ == "__main__":
    alt = alternate_search()
    print("Alternative global search")
    show(alt, 8)
    A = np.unique(np.vstack([first[:500, 1:], alt[:500, 1:]]).astype("int"), axis=0)

    # marginalize over several nuisance models, then verify a full neighborhood in four dimensions
    def rank(cand):
        scores = []
        for k, op in [(6, 2), (10, 0), (12, 2), (15, 2)]:
            scores.append(score(cand, k, op)[0])
        cost = np.mean(scores, axis=0)
        rank = np.column_stack([cost - cost.min(), cand])[np.argsort(cost)]
        show(rank, 6)
        return rank

    rank0 = rank(A)
    top = rank0[0, 1:].astype("int")
    grid = top + np.indices((5,) * 4).reshape(4, -1).T - 2
    grid = grid[
        (grid[:, 0] >= 673)
        & (grid[:, -1] <= 1300)
        & (np.diff(grid, axis=1) >= 48).all(1)
    ]
    ranked = rank(grid)
    print(ranked[:12])
    solution = ranked[0, 1:].astype("int").tolist()
    assert (
        len(solution) == 4
        and min(np.diff(solution)) >= 48
        and solution[0] >= 673
        and solution[3] <= 1300
    )
    sys.stdout.write(json.dumps(dict(slots=solution)))
