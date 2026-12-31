"""Check a saved JEPA comparison with the Python standard library, offline."""

import argparse
import gzip
import json
import math
from collections import Counter
from hashlib import sha256
from pathlib import Path

import fixture as f
from run import FILES, pairs

ARCHIVE = f.HERE / "results/holdout"


def require(test, message):
    if not test:
        raise ValueError(message)


def audit(folder):
    info = json.loads((folder / "manifest.json").read_text())
    count = info["trials_per_group"]
    programs = info["programs"]
    if folder.resolve() == ARCHIVE.resolve():
        require(
            info["commit"] == "6fed76b537c44570670dd9a729c3ce99284529eb"
            and info["master_seed"] == 8404249096434371782
            and info["shift_mm"] == [0, 15]
            and count == 1000,
            "Published configuration mismatch",
        )
    require(info["command"] == "score", "Expected a score batch")
    require(info["tasks"] == list(f.TASKS), "Unexpected task list")
    require(info["sha256"] == f.HASHES, "Shared source hashes differ")
    require(info["git_status"] == "", "Scored a modified worktree")
    require(set(programs) == {"ours", "reference"}, "Need a paired comparison")
    require(
        programs["reference"] == {"bytes": 999, "sha256": f.HASHES[f.REFERENCE]},
        "Reference mismatch",
    )
    source = FILES["ours"].read_bytes()
    require(
        programs["ours"] == {"bytes": len(source), "sha256": sha256(source).hexdigest()},
        "Local policy differs from the tested version",
    )
    require(len(source) < 999, "Policy is over budget")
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
                for name in ("ours", "reference"):
                    row = json.loads(next(records))
                    key = (name, task, mm)
                    require(
                        (row["policy"], row["task"], row["shift_mm"], row["seed"]) == (*key, seed),
                        "Unexpected trial order or missing trial",
                    )
                    require(row["passed"] == (row["reason"] == "ok"), "Inconsistent verdict")
                    if name == "ours":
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
    print(f"Verified {len(seen):,} distinct starts, {4 * len(seen):,} trials, {len(source)} bytes.")
    for name in programs:
        worst = min(scores[name, t, mm] for t in f.TASKS for mm in (normal, radius))
        print(f"{name} · lowest success rate {worst / count:.2%}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", nargs="?", type=Path, default=ARCHIVE)
    audit(cli.parse_args().folder)
