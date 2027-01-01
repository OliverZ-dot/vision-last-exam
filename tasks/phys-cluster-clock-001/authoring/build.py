"""Reconstruct all images and the archive-clock answer, without running a solver."""

import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
from astropy.io import fits
from freeze import protocol
from PIL import Image


def stack(frames):
    z = np.rint(frames.mean(axis=0))
    assert z.max() <= 65535 and z.min() >= 0
    return z.astype(np.uint16)


def archive(src):
    if zipfile.is_zipfile(src):
        with zipfile.ZipFile(src) as zipdata:
            (name,) = [n for n in zipdata.namelist() if n.lower().endswith(".fits")]
            doc = io.BytesIO(zipdata.read(name))
    else:
        doc = src
    with fits.open(doc, memmap=False) as fitsdata:
        table = fitsdata[1].data
        f = table["FLUX"].astype(float)
        t = table["TIME"].astype(float)
        q = table["QUALITY"].astype(int)
        assert f.shape == (1248, 56, 56)
        assert fitsdata[1].header["BJDREFI"] == 2457000
        c, mid, first, later, draws = protocol(t, q, np.isfinite(f).all(axis=(1, 2)))
        assert np.max(abs(c - (t - t[0]) * 48)) < 0.02
        assert mid == 620 and len(first) == 557 and len(later) == 588
        assert (c[mid], c[-1]) == (673, 1300)
        return f, t, q, c, first, later, draws


def images(f, c, first, later, draws, d):
    d.mkdir(exist_ok=True, parents=True)
    panels = np.zeros((128, 56, 56), np.uint16)
    for i in range(620 // 7):
        idx = first[c[first] // 7 == i]
        if len(idx) == 7:
            panels[i] = stack(f[idx])
    assert np.count_nonzero(panels.max((1, 2))) == 69
    for i, a in enumerate(panels.reshape(2, 8, 8, 56, 56)):
        sheet = a.transpose(0, 2, 1, 3).reshape(448, 448)
        Image.fromarray(sheet).save(d / ("log%02d.png" % i))
    Image.fromarray(stack(f[draws[0]])).save(d / "stack.png")


def build(src, out):
    f, t, q, c, first, later, draws = archive(src)
    images(f, c, first, later, draws, out / "assets")
    selected = draws[0]

    def put(name, obj):
        (out / name).write_text(
            json.dumps(obj, indent=2) + "\n", encoding="utf-8", newline="\n"
        )

    put("gt.json", {"slots": c[selected].tolist()})
    put(
        "time_record.json",
        dict(
            first_time=float(t[0]),
            time_reference="TDB minus JD 2457000",
            row_indices_zero_based=selected.tolist(),
            time=t[selected].tolist(),
            quality=q[selected].tolist(),
            maximum_grid_error_slots=float(np.max(abs(c - (t - t[0]) * 48))),
            flux_sha256=hashlib.sha256(f.astype("<f4").tobytes()).hexdigest(),
            time_sha256=hashlib.sha256(t.astype("<f8").tobytes()).hexdigest(),
        ),
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
