import json
import sys
from pathlib import Path


def reject(_):
    raise ValueError("invalid JSON number")


def unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate key")
    return obj


def same(x, y):
    if type(x) is not dict or x.keys() != y.keys():
        return False
    z = x["site"]
    if type(z) is not list or len(z) != 4 or any(type(a) is not int for a in z):
        return False
    u, v, a, s = z
    h, k, b, d = y["site"]
    return (
        max(abs(u), abs(v)) <= 280
        and 0 <= a < 720
        and s == d
        and (u - h) ** 2 + (v - k) ** 2 <= 81
        and abs((a - b + 360) % 720 - 360) <= 5
    )


def grade(path):
    expected = json.loads(Path(__file__).with_name("gt.json").read_text("utf-8"))
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
            return 0
        prediction = json.loads(
            path.read_bytes().decode("utf-8"),
            object_pairs_hook=unique,
            parse_constant=reject,
            parse_float=reject,
        )
        return int(same(prediction, expected))
    except (OSError, ValueError, RecursionError, OverflowError):
        return 0


if __name__ == "__main__":
    answer, reward, report = map(Path, sys.argv[1:])
    value = grade(answer)
    report.write_text(json.dumps({"reward": value}) + "\n", encoding="utf-8")
    reward.write_text(str(value) + "\n", encoding="ascii")
