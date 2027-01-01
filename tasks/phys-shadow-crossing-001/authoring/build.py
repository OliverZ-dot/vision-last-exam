"""Real GOES ABI imagery. The labels use only the NASA eclipse path tables."""

import sys, json
from pathlib import Path
import h5py
import numpy as np
from PIL import Image


def project(lat, lon):
    p, t = np.deg2rad([lat, lon + 75])
    a = 6378137.0
    ratio = (6356752.31414 / a) ** 2
    r = a / np.sqrt(1 - (1 - ratio) * np.sin(p) ** 2)
    x = 35786023 + a - r * np.cos(p) * np.cos(t)
    y = r * np.cos(p) * np.sin(t)
    z = r * ratio * np.sin(p)
    col = (np.arcsin(y / np.linalg.norm([x, y, z])) + 0.101346) / 0.000028
    row = (np.arctan(z / x) - 0.128226) / -0.000028
    return np.array([(col - 600.5) / 2, (row - 440.5) / 2])


# Central line coordinates, every 120 seconds, 16:48-16:54 and 18:30-18:36 UT.
# Numeric positions only. Latitude north, longitude west, degrees and arcminutes.
events = [
    [
        (31, 10.6, 101, 12.4),
        (30, 29.9, 100, 23.6),
        (29, 49.8, 99, 37),
        (29, 10.4, 98, 52.6),
    ],
    [
        (28, 53.6, 100, 30.7),
        (29, 27.6, 99, 54.5),
        (30, 1.5, 99, 17.5),
        (30, 35.4, 98, 39.9),
    ],
]


def truth():
    paths = [
        np.array([project(a + b / 60, -c - d / 60) for a, b, c, d in t]) for t in events
    ]
    hits = []
    for x, y in zip(paths[0], paths[0][1:]):
        for v, w in zip(paths[1], paths[1][1:]):
            a, b = np.linalg.solve(np.column_stack([y - x, v - w]), v - x)
            if 0 <= a < 1 and 0 <= b < 1:
                hits.append(x + a * (y - x))
    assert len(hits) == 1
    bearings = [
        np.rad2deg(np.arctan2(*(p[1][::-1] - p[-2][::-1]) * -1)) % 360 for p in paths
    ]
    print(paths, hits, bearings)
    c, r = hits[0]
    return dict(
        crossing=np.rint([r, 999 - c, *[(a - 90) % 180 for a in bearings]])
        .astype(int)
        .tolist()
    )


if __name__ == "__main__":
    Path("gt.json").write_text(json.dumps(truth()))
    ranges = []
    for label, kind in zip("ab", ["ring", "total"]):
        frames = []
        for i in range(6):
            with h5py.File(Path(sys.argv[1]) / f"{kind}{i}.nc") as f:
                assert np.allclose(f["x"].attrs["add_offset"], -0.101346)
                assert np.allclose(f["y"].attrs["add_offset"], 0.128226)
                assert (
                    f["goes_imager_projection"].attrs["longitude_of_projection_origin"][
                        0
                    ]
                    == -75
                )
                a = f["CMI"][440:2440, 600:2600].astype("uint16")
                assert a.max() < 65535
                q = np.rint(a.reshape(1000, 2, 1000, 2).mean((1, 3))).astype("uint16")
                q[333:667, 333:667] = 65535
                frames.append(
                    np.rot90(np.median(q.reshape(125, 8, 125, 8), axis=(1, 3)))
                )
        stack = np.array(frames)
        invalid = (stack.max(0) >= 65535) | (stack.min(0) <= 3)
        values = np.log(np.maximum(stack, 1))
        ranges.append(np.where(invalid, np.nan, np.ptp(values, axis=0)))
    d = ranges[0] - ranges[1]
    codes = 32768 + np.rint(4096 * np.abs(d))
    assert np.nanmin(codes) > 0 and np.nanmax(codes) < 65536
    Image.fromarray(np.nan_to_num(codes).astype("uint16")).save("contrast.png")
