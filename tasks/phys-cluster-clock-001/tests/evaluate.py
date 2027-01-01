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
    a = x["slots"]
    if (
        type(a) is not list
        or len(a) != 4
        or any(type(v) is not int or v < 673 or v > 1300 for v in a)
    ):
        return False
    if any(v - u < 48 for u, v in zip(a, a[1:])):
        return False
    return all(abs(v - w) <= 1 for v, w in zip(a, y["slots"]))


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
