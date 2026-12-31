"""Check a saved JEPA comparison with the Python standard library, offline."""

import argparse
import gzip
import json
import math
import random
from collections import Counter
from hashlib import sha256
from pathlib import Path

import fixture as f
from run import FILES, pairs

RESULTS = f.HERE / "results"
BASE = "6fed76b537c44570670dd9a729c3ce99284529eb"
FOLLOWUP = "8bd7910ed90b3ff4c0419bc4ba5dab2bc1a777fe"
ARCHIVES = {
    "holdout": (BASE, 8404249096434371782, ("ours", "reference")),
    "descent": (FOLLOWUP, 10654209662134366932, ("descent",)),
    "shove": (FOLLOWUP, 17818726752908231944, ("ours", "reference", "descent")),
}


def require(test, message):
    if not test:
        raise ValueError(message)


def audit(folder):
    info = json.loads((folder / "manifest.json").read_text())
    count = info["trials_per_group"]
    programs = info["programs"]
    if folder.resolve().parent == RESULTS.resolve() and folder.name in ARCHIVES:
        commit, seed, names = ARCHIVES[folder.name]
        require(
            info["commit"] == commit
            and info["master_seed"] == seed
            and tuple(programs) == names
            and count == 1000
            and info["shift_mm"] == ([15] if folder.name == "shove" else [0, 15]),
            "Published configuration mismatch",
        )
    require(info["sha256"] == f.HASHES, "Shared source hashes differ")
    require(info["git_status"] == "", "Scored a modified worktree")
    for name, details in programs.items():
        if name == "reference":
            expected = {"bytes": 999, "sha256": f.HASHES[f.REFERENCE]}
        else:
            source = FILES[name].read_bytes()
            require(len(source) < 999, "Policy is over budget")
            expected = {"bytes": len(source), "sha256": sha256(source).hexdigest()}
        require(details == expected, f"{name} differs from the tested version")
    if info["command"] == "timing" and info["master_seed"] is not None:
        return audit_shoves(folder, info)
    require(info["command"] == "score", "Expected a score batch")
    require(info["tasks"] == list(f.TASKS), "Unexpected task list")
    first = next(iter(programs))
    normal, radius = info["shift_mm"]
    require(normal == 0 and radius > 0, "Expected paired conditions")
    scores = Counter()
    failures = Counter()
    seen = set()
    with gzip.open(folder / "trials.jsonl.gz", "rt") as records:
        for task, seed in pairs(info["master_seed"], count):
            require(seed not in seen and seed >= 8, "Duplicate or public seed")
            seen.add(seed)
            for mm in (normal, radius):
                for name in programs:
                    row = json.loads(next(records))
                    key = (name, task, mm)
                    require(
                        (row["policy"], row["task"], row["shift_mm"], row["seed"]) == (*key, seed),
                        "Unexpected trial order or missing trial",
                    )
                    require(row["passed"] == (row["reason"] == "ok"), "Inconsistent verdict")
                    if name == first:
                        start = row["start"]
                        if mm == 0:
                            base = start
                        else:
                            for a, b in zip(base, start, strict=True):
                                require(
                                    a[2:] == b[2:]
                                    and math.isclose(
                                        math.dist(a[:2], b[:2]) * 1000, radius, abs_tol=1e-8
                                    ),
                                    "Wrong shift or changed height/yaw",
                                )
                    else:
                        require(row["start"] == start, "Mismatched starts")
                    if row["passed"]:
                        require(row["stable"] >= 5 and not row["manual"], "Invalid pass")
                        if task == "push":
                            require(
                                len(row["shifts"]) == 1 and row["shifts"][0] > 0.004,
                                "Push did not move J",
                            )
                        scores[key] += 1
                    else:
                        failures[key, row["reason"]] += 1
                        print("Failed", *key, seed, row["reason"])
        require(next(records, None) is None, "Unexpected extra trial")
    summary = json.loads((folder / "summary.json").read_text())
    expected = {(p, t, m) for p in programs for t in f.TASKS for m in (0, radius)}
    for group in summary:
        key = group["policy"], group["task"], group["shift_mm"]
        expected.remove(key)
        reasons = {r: n for (k, r), n in failures.items() if k == key}
        require(
            group["failures"] == reasons
            and group["trials"] == count
            and group["passed"] == scores[key]
            and group["meets_99"] == (100 * scores[key] >= 99 * count),
            "Summary differs from trial records",
        )
    require(not expected, "Missing summary groups")
    print(f"Verified {len(seen):,} base layouts, {2 * len(programs) * len(seen):,} trials.")
    for name in programs:
        worst = min(scores[name, t, mm] for t in f.TASKS for mm in (normal, radius))
        print(f"{name} · {programs[name]['bytes']} bytes · lowest success rate {worst / count:.2%}")
    return seen


def audit_shoves(folder, info):
    master = info["master_seed"]
    count = info["trials_per_group"]
    rng = random.Random(f"push/{master}")
    scores = Counter()
    seen = set()
    with gzip.open(folder / "trials.jsonl.gz", "rt") as records:
        for task, seed in pairs(master, count):
            if task != "push":
                continue
            seen.add(seed)
            tick, angle = rng.randint(29, 54), rng.random() * math.tau
            start = None
            for name in info["programs"]:
                row = json.loads(next(records))
                require(
                    (
                        row["policy"],
                        row["task"],
                        row["seed"],
                        row["push_tick"],
                        row["direction_rad"],
                        row["shift_mm"],
                    )
                    == (name, task, seed, tick, angle, 15),
                    "Mismatched push schedule",
                )
                if start is None:
                    start = row["start"]
                require(row["start"] == start, "Mismatched starting poses")
                require(row["passed"] == (row["reason"] == "ok"), "Inconsistent verdict")
                if row["passed"]:
                    require(
                        row["stable"] >= 5 and not row["manual"] and row["shifts"][0] > 0.004,
                        "Invalid push pass",
                    )
                    scores[name] += 1
        require(next(records, None) is None and len(seen) == count, "Wrong number of trials")
    expected = [
        {"push_tick": "random", "policy": name, "passed": scores[name], "trials": count}
        for name in info["programs"]
    ]
    require(json.loads((folder / "summary.json").read_text()) == expected, "Push summary differs")
    for name in info["programs"]:
        print(f"{name} · randomized push {scores[name]}/{count}")
    return seen


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "folder", nargs="?", type=Path, help="Defaults to all three archived random batches"
    )
    folder = cli.parse_args().folder
    if folder:
        audit(folder)
    else:
        seen = set()
        for name in ARCHIVES:
            batch = audit(RESULTS / name)
            require(seen.isdisjoint(batch), "Reused seed across evaluations")
            seen.update(batch)
        print(f"{len(seen):,} distinct base layouts across the three batches.")
