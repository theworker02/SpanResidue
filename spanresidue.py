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


def evaluate_limits(report: dict, limits: list[str]) -> list[dict]:
    """Require every requested numeric ceiling to be satisfied."""
    import math

    checks = []
    for rule in limits:
        field, sep, raw = rule.partition("=")
        actual = report.get(field)
        if not sep or type(actual) not in (int, float):
            raise ValueError(
                "Input limit must reference a numeric field in the new analysis"
            )
        maximum = int(raw) if raw.lstrip("-").isdigit() else float(raw)
        if not math.isfinite(maximum) or not math.isfinite(actual):
            raise ValueError("Input limits must be finite")
        checks.append(
            {
                "field": field,
                "maximum": maximum,
                "actual": actual,
                "passed": actual <= maximum,
            }
        )
    return checks


def baseline_changes(path: Path, report: dict) -> dict:
    """Compare only top-level numeric metrics from this analysis."""
    import math

    limit = 16 * 1024 * 1024
    try:
        with path.open("rb") as stream:
            raw = stream.read(limit + 1)
        if len(raw) > limit:
            raise ValueError("Input baseline exceeds 16 MiB")
        data = json.loads(raw)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("Input baseline must be a readable JSON report") from exc
    previous = data.get("frontier") if isinstance(data, dict) else None
    if not isinstance(previous, dict) or not previous:
        raise ValueError("Input baseline requires a frontier report")
    changes = {}
    for field, current in report.items():
        if type(current) not in (int, float):
            continue
        before = previous.get(field)
        if type(before) not in (int, float) or not math.isfinite(before):
            raise ValueError(f"Input baseline needs a finite number for {field}")
        delta = current - before
        if not math.isfinite(delta):
            raise ValueError(f"Input delta for {field} must be finite")
        changes[field] = {"previous": before, "current": current, "delta": delta}
    return changes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path0", type=Path, metavar="SPANS")
    parser.add_argument(
        "--concurrency",
        action="store_true",
        help="Find hidden parallel work and the time uniquely occupied by each child span.",
    )
    parser.add_argument(
        "--frontier",
        action="store_true",
        help="Attribute each instant of a trace to its deepest active operations.",
    )
    parser.add_argument(
        "--limit",
        action="append",
        default=[],
        metavar="FIELD=MAX",
        help="Fail with status 1 if a numeric frontier metric exceeds its ceiling. Repeatable.",
    )
    parser.add_argument(
        "--html",
        type=Path,
        metavar="NEW_FILE.html",
        help="Save an offline report without overwriting an existing file",
    )
    parser.add_argument("--version", action="version", version="%(prog)s 0.4.0")
    parser.add_argument(
        "--baseline",
        type=Path,
        metavar="REPORT.json",
        help="Compare numeric frontier metrics with a saved JSON report",
    )
    parser.add_argument(
        "--max-delta",
        action="append",
        metavar="FIELD=MAX",
        help="Fail when current minus baseline exceeds MAX (repeatable)",
    )
    args = parser.parse_args()
    if args.baseline is not None and not (args.frontier):
        parser.error("--baseline requires --frontier")
    if args.max_delta and args.baseline is None:
        parser.error("--max-delta requires --baseline")
    if args.limit and not (args.frontier):
        parser.error("--limit requires --frontier")
    try:
        result = analyze(args.path0)
        if args.concurrency:
            result["concurrency"] = concurrency(args.path0)
        if args.frontier:
            from spanresidue_analysis import frontier

            report = frontier(args.path0)
            result["frontier"] = report
            if args.limit:
                result["checks"] = evaluate_limits(report, args.limit)
            if args.baseline is not None:
                changes = baseline_changes(args.baseline, report)
                result["changes"] = changes
                if args.max_delta:
                    deltas = {key: row["delta"] for key, row in changes.items()}
                    result["delta_checks"] = evaluate_limits(deltas, args.max_delta)
        payload = json.dumps(result, indent=2, allow_nan=False)
        if args.html is not None:
            from report_view import export_report

            export_report(args.html, payload)
        print(payload)
        if any(
            not check["passed"]
            for group in ("checks", "delta_checks")
            for check in result.get(group, [])
        ):
            raise SystemExit(1)
    except FileExistsError:
        parser.error("Report destination already exists. Choose a new .html filename.")
    except ValueError as exc:
        if type(exc) is ValueError and exc.args and str(exc).startswith("Input "):
            parser.error(str(exc))
        parser.error(
            "Invalid data or metric limit. Check input schema and FIELD=MAX values."
        )
    except (
        OSError,
        IndexError,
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
