"""Recover geometry from the public PNG before opening either hidden event."""

from pathlib import Path
import sys
import numpy as np
import h5py

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
from recover import estimate, read, pred


def withheld(k, folder):
    frames = []
    for i in range(6):
        with h5py.File(folder / f"{k}{i}.nc") as f:
            a = f["CMI"][440:2440, 600:2600].astype(float)
        m = np.rint(a.reshape(1000, 2, 1000, 2).mean((1, 3)))
        m[333:667, 333:667] = 65535
        frames.append(np.rot90(np.median(m.reshape(125, 8, 125, 8), axis=(1, 3))))
    return np.ptp(np.log(np.maximum(frames, 1)), axis=0)


def main(folder):
    im = read(root / "environment/assets")
    w = estimate(im)
    y, x = np.nonzero(np.isfinite(im))
    xx, yy = 8 * x + 3.5, 8 * y + 3.5
    predicted = [pred(xx, yy, w[:8], True), pred(xx, yy, w[8:], False)]
    signed = predicted[0] - predicted[1]
    actual = [withheld(k, folder)[y, x] for k in ("ring", "total")]
    d = actual[0] - actual[1]
    assert np.max(np.abs(np.abs(d) - im[y, x])) < 0.5001 / 4096
    for cut in (0, 0.25, 0.50):
        m = np.abs(d) > cut
        print(
            "absolute contrast above",
            cut,
            "cells",
            m.sum(),
            "predicted sign",
            np.mean(signed[m] * d[m] > 0),
            "majority",
            max(np.mean(d[m] > 0), np.mean(d[m] < 0)),
        )
    print("correlations: predicted rows vs archived columns")
    print(np.corrcoef(predicted + actual)[:2, 2:])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
