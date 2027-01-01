"""Enumerate *all* exact matches without using the sampling rule or target times.

This forensic check needs the withheld orbit. It is separate from blind recovery.
"""

import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
from astropy.io import fits
from PIL import Image
from scipy.spatial import cKDTree


def check(source, image):
    if zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as z:
            (filename,) = [s for s in z.namelist() if s.lower().endswith(".fits")]
            source = io.BytesIO(z.read(filename))
    with fits.open(source, memmap=False) as data:
        t = data[1].data["TIME"].astype(np.float64)
        f = data[1].data["FLUX"].astype(np.float64)
    clock = np.rint(48 * (t - t[0])).astype(int)
    ok = (clock >= 673) & (clock <= 1300) & np.isfinite(f).all(axis=(1, 2))
    # Include even flagged frames if their pixel values are finite.
    x = f[ok].reshape(ok.sum(), -1)
    c = clock[ok]
    assert np.all(np.diff(c) > 0) and np.max(np.abs(x)) < 1e9
    y = np.asarray(Image.open(image), dtype=float).ravel()
    i, j = np.where(c[None, :] - c[:, None] >= 48)
    count = int((len(i) - np.searchsorted(c[i], c[j] + 48)).sum())

    # A value rounding to y must lie in [y-0.5,y+0.5], including ties.
    # Thus the second pair sum must lie in a closed box of radius 2
    # about 4*y minus the first pair sum on ANY subset of pixels.
    cols = np.argsort(x.std(0))[-12:]
    z = x[:, cols]
    s = z[i] + z[j]
    tree = cKDTree(s)
    hits = tree.query_ball_point(4 * y[cols] - s, 2.0001, p=np.inf, eps=0)
    matches = []
    checked = 0
    for a, candidates in enumerate(hits):
        for b in candidates:
            if c[i[b]] - c[j[a]] < 48:
                continue
            rows = [i[a], j[a], i[b], j[b]]
            checked += 1
            if np.array_equal(np.rint(x[rows].mean(0)), y):
                matches.append(c[rows].tolist())
    return dict(finite_frames=len(c), pairs=len(i), legal_quartets=count,
                survivors_checked_on_all_pixels=checked, exact_matches=matches)


if __name__ == "__main__":
    target = Path(__file__).resolve().parents[1] / "environment/assets/stack.png"
    print(json.dumps(check(Path(sys.argv[1]), target), indent=2))
