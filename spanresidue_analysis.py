import json
from collections import defaultdict
from pathlib import Path


def ancestry(key: str, parents: dict) -> list:
    chain = []
    while key is not None:
        chain.append(key)
        key = parents[key]
    return chain[::-1]


def frontier(path: Path) -> dict:
    from spanresidue import analyze

    analyze(path)
    spans = json.loads(path.read_text(encoding="utf8"))
    parents = {s["id"]: s.get("parent") for s in spans}
    events = defaultdict(list)
    for row in spans:
        if row["end"] > row["start"]:
            events[row["start"]].append((row["id"], 1))
            events[row["end"]].append((row["id"], -1))
    active = set()
    child_count = defaultdict(int)
    leaves = set()
    totals = {key: {"solo": 0, "shared": 0, "attributed": 0.0} for key in parents}
    timeline = []
    last = min(events, default=0)
    busy = parallel = peak = 0
    for t in sorted(events):
        if last < t:
            dt = t - last
            n = len(leaves)
            peak = max(peak, n)
            busy += dt if n else 0
            parallel += dt if n > 1 else 0
            for key in leaves:
                totals[key]["solo" if n == 1 else "shared"] += dt
                totals[key]["attributed"] += dt / n
            timeline.append({"start": last, "end": t, "active": sorted(leaves)})
        # Recompute only the changed spans and their immediate parents after all ties.
        changed = set()
        for key, sign in events[t]:
            (active.add if sign > 0 else active.remove)(key)
            changed.add(key)
            parent = parents[key]
            if parent is not None:
                child_count[parent] += sign
                changed.add(parent)
        for key in changed:
            (leaves.add if key in active and not child_count[key] else leaves.discard)(
                key
            )
        last = t
    order = sorted(totals, key=lambda key: (-totals[key]["attributed"], key))
    return {
        "busy": busy,
        "parallel": parallel,
        "peak": peak,
        "segments": timeline,
        "ranking": [dict(id=k, path=ancestry(k, parents), **totals[k]) for k in order],
    }
