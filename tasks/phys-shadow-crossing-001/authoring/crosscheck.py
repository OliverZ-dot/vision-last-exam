"""Sensitivity of the predicted crossing to ephemeris interpolation and dark pixels."""

from pathlib import Path
from PIL import Image
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import root
from build import events, project


def geometry(order):
    f = []
    for track in events:
        q = np.array([project(a + b / 60, -c - d / 60) for a, b, c, d in track])
        y = np.stack([q[:, 1], 999 - q[:, 0]], axis=1)
        if order == 3:
            f.append(CubicSpline(np.arange(4), y))
        else:
            m, b = np.polyfit(np.arange(4), y, 1)
            f.append(lambda t, m=m, b=b: b + m * t)
    z = root(lambda p: f[0](p[0]) - f[1](p[1]), [1.5, 1.5])
    assert z.success and np.all((z.x >= 0) & (z.x <= 3))
    a = []
    for g, t in zip(f, z.x):
        dx, dy = g(t + 0.001) - g(t - 0.001)
        a.append(np.rad2deg(np.arctan2(dy, dx)) % 180)
    return np.r_[f[0](z.x[0]), a]


if __name__ == "__main__":
    for order in [1, 3]:
        print(order, geometry(order))
    # Near-totality causes a trail of masked cells. Inspect what it reveals.
    a = np.array(
        Image.open(
            Path(__file__).resolve().parents[1] / "environment/assets/contrast.png"
        )
    )
    y, x = np.nonzero(a == 0)
    outside = (x < 41) | (x > 83) | (y < 41) | (y > 83)
    X = np.stack([x[outside], y[outside]])
    v = np.linalg.eigh(np.cov(X))[1][:, -1]
    print(
        "zeros outside oversized central exclusion",
        X.shape[1],
        "mask tilt",
        np.rad2deg(np.arctan2(v[1], v[0])) % 180,
    )
