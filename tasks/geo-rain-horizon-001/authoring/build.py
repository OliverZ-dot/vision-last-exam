import sys, math, json, hashlib
import numpy as np
from pathlib import Path
from PIL import Image
from scipy.ndimage import gaussian_filter1d
from metpy.io.nexrad import Level2File


def sweep(name, offset, sign, phase):
    vol = Level2File(str(name))
    rays = vol.sweeps[0]
    site = rays[0][1]
    az = np.array([r[0].az_angle for r in rays])
    nearest = abs(
        (az[:, None] - (offset + sign * np.arange(720)) * 0.5 + 180) % 360 - 180
    ).argmin(0)
    lines = []
    for k in nearest:
        h, x = rays[k][-1][b"PHI" if phase else b"REF"]
        assert h.first_gate == 2.125 and h.gate_width == 0.25
        if phase:
            lines.append(x)
        else:
            t = x[:1200].reshape(-1, 2)
            y = np.nansum(t, 1) / np.maximum(np.isfinite(t).sum(1), 1)
            lines.append(
                np.where(np.isfinite(t).any(1), np.clip(80 + y * 2, 1, 255), 0)
            )
    if phase:
        x = np.asarray(lines)
        z = np.where(np.isfinite(x), np.exp(1j * np.deg2rad(x)), 0)
        z = gaussian_filter1d(z, 4.0, axis=1, mode="constant")
        w = z[:, 20:] * z[:, :-20].conj()
        r = np.where((abs(z[:, 20:]) > 0.6) & (abs(z[:, :-20]) > 0.6))
        lines = np.zeros((720, 180))
        np.add.at(
            lines,
            (
                r[0],
                np.clip(
                    np.round(np.angle(w[r], deg=True) * 2).astype(int) + 60, 0, 179
                ),
            ),
            1,
        )
    return (site.lat, site.lon), np.rint(lines)


if __name__ == "__main__":
    base = Path(sys.argv[1])
    output = Path(sys.argv[2])
    output.mkdir(exist_ok=True, parents=True)
    for fn, rec in json.loads(
        Path(__file__).with_name("sources.json").read_text()
    ).items():
        assert hashlib.sha256((base / fn).read_bytes()).hexdigest() == rec["sha256"]
    key = np.random.default_rng(11603)
    a, b = key.integers(0, 720, 2)
    sign = int(key.choice([-1, 1]))
    perm = key.permutation(4)
    add = np.r_[0, key.integers(0, 720, 3)]
    for tag, site, offset, sig in [("map", "KTLX", a, 1), ("sky", "KFDR", b, sign)]:
        pics = []
        for name in sorted(
            base / fn
            for fn in json.loads(Path(__file__).with_name("sources.json").read_text())
            if fn.startswith(site)
        ):
            loc, y = sweep(name, offset, sig, tag == "sky")
            pics.append(y)
            print(name.name, loc, offset, sig, y.shape)
        if tag == "map":
            lat, lon = loc
        if tag == "sky":
            pics = [np.roll(pics[j], -int(inc), axis=0) for j, inc in zip(perm, add)]
        Image.fromarray(
            np.vstack(pics).astype("uint16" if tag == "sky" else "uint8")
        ).save(output / (tag + ".png"))
    east = 6371 * math.radians(loc[1] - lon) * math.cos(math.radians(lat))
    north = 6371 * math.radians(loc[0] - lat)
    c, s = math.cos(math.radians(a * 0.5)), math.sin(math.radians(a * 0.5))
    ans = [
        round(c * east - s * north),
        round(s * east + c * north),
        int(b - a) % 720,
        sign,
    ]
    print(ans)
    (output.parent / "gt.json").write_text(json.dumps(dict(site=ans)) + "\n")
