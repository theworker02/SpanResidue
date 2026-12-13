"""Calculate exclusive span time when child operations overlap."""

import argparse
import json
from collections import defaultdict
from graphlib import TopologicalSorter
from pathlib import Path


def analyze(path0: Path) -> dict[str, object]:
    data = json.loads(path0.read_text(encoding="utf8"))
    if not isinstance(data, list):
        raise TypeError("Expected array")
    spans, graph = {}, {}
    children = defaultdict(list)
    for row in data:
        key, parent = row["id"], row.get("parent")
        start, end = row["start"], row["end"]
        if not isinstance(key, str) or not key or key in spans:
            raise ValueError("Invalid span")
        if type(start) is not int or type(end) is not int or end < start:
            raise ValueError("Invalid range")
        spans[key] = start, end
        graph[key] = [] if parent is None else [parent]
        if parent is not None:
            children[parent].append((start, end))
    answers = {}
    for key in TopologicalSorter(graph).static_order():
        start, end = spans[key]
        cursor, covered = start, 0
        for left, right in sorted(children[key]):
            if left < start or right > end:
                raise ValueError("Out of bounds")
            covered += max(0, right - max(cursor, left))
            cursor = max(cursor, right)
        answers[key] = {"total": end - start, "exclusive": end - start - covered}
    return {"spans": answers}


def concurrency(path: Path) -> dict:
    rows = json.loads(path.read_text(encoding="utf8"))
    groups = defaultdict(list)
    for row in rows:
        if row.get("parent") is not None:
            groups[row["parent"]].append(row)
    reports = {}
    for parent in rows:
        key = parent["id"]
        if not groups[key]:
            continue
        events = defaultdict(list)
        solo = {}
        for child in groups[key]:
            cid = child["id"]
            solo[cid] = 0
            if child["start"] < child["end"]:
                events[child["start"]].append((cid, True))
                events[child["end"]].append((cid, False))
        last = parent["start"]
        active = set()
        occupancy = defaultdict(int)
        for t in sorted(set(events) | {parent["end"]}):
            if t > last:
                occupancy[len(active)] += t - last
                if len(active) == 1:
                    solo[next(iter(active))] += t - last
            for cid, starts in events[t]:
                (active.add if starts else active.remove)(cid)
            last = t
        excess = sum((k - 1) * v for k, v in occupancy.items() if k > 1)
        reports[key] = {
            "histogram": dict(occupancy),
            "peak": max(occupancy, default=0),
            "solo": solo,
            "double_counted_time": excess,
        }
    return reports


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path0", type=Path, metavar="SPANS")
    parser.add_argument(
        "--concurrency",
        action="store_true",
        help="Find hidden parallel work and the time uniquely occupied by each child span.",
    )
    args = parser.parse_args()
    try:
        result = analyze(args.path0)
        if args.concurrency:
            result["concurrency"] = concurrency(args.path0)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (
        OSError,
        IndexError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        OverflowError,
        RecursionError,
    ) as exc:
        parser.error(
            f"Cannot process input ({type(exc).__name__}). Check input files and the format in README.md."
        )


if __name__ == "__main__":
    main()
