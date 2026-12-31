# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#   "mujoco==4.2.0", "numpy==2.6.0", "scipy==1.18.1", "scikit-learn==1.10.0",
# ]
# ///
"""Separate push diagnostic. Sweep delay, or randomize time and direction."""

import argparse
import gzip
import json
import math
import os
import random
import secrets
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import fixture as f
import run

TICKS = (29, 34, 39, 44, 49, 54)
NAMES = ("ours", "reference", "descent")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, help="New directory for all verdicts")
    cli.add_argument("--workers", type=int, default=min(os.cpu_count() or 1, 6))
    cli.add_argument("--trials", type=int, help="Use this many fresh starts with random pushes")
    cli.add_argument("--seed", type=int, help="Master seed for random pushes")
    args = cli.parse_args()
    f.prepare()
    args.command = "timing"
    if args.trials is None:
        if args.seed is not None:
            cli.error("Specify --trials to randomize pushes")
        args.shifts, args.trials = [0], 8
        requests = [(tick, i, tick, math.pi / 2) for tick in TICKS for i in range(8)]
    else:
        if not 1 <= args.trials <= 10000:
            cli.error("Use between 1 and 10000 random starts")
        args.shifts = [15]
        if args.seed is None:
            args.seed = secrets.randbits(64)
        rng = random.Random(f"push/{args.seed}")
        requests = [
            ("random", s, rng.randint(TICKS[0], TICKS[-1]), rng.random() * math.tau)
            for task, s in run.pairs(args.seed, args.trials)
            if task == "push"
        ]
    folder = run.manifest(NAMES, args)
    metadata = folder / "manifest.json"
    info = json.loads(metadata.read_text())
    info.update(
        tasks=["push"],
        ticks=TICKS if args.seed is None else [*range(29, 55)],
        direction="+Y" if args.seed is None else "uniform angle",
    )
    metadata.write_text(json.dumps(info, indent=2) + "\n")
    hits = Counter()
    with (
        gzip.open(folder / "trials.jsonl.gz", "wt") as stream,
        ProcessPoolExecutor(args.workers, initializer=run.worker, initargs=(NAMES,)) as pool,
    ):
        for i in range(0, len(requests), 200):
            chunk = requests[i : i + 200]
            scenes = f.scenes([("push", seed) for _, seed, _, _ in chunk])
            for scene, (_, seed, tick, angle) in zip(scenes, chunk, strict=True):
                event = scene["pushes"][0]
                if scene["seed"] != seed or event["tick"] != 29 or event["index"] != 0:
                    raise ValueError("Unexpected public push schedule")
                event.update(tick=tick, a=angle)
            results = pool.map(run.evaluate, ((s, args.shifts) for s in scenes), chunksize=2)
            for rows, (group, seed, tick, angle) in zip(results, chunk, strict=True):
                for record in rows:
                    hits[group, record["policy"]] += record["passed"]
                    record.update(push_tick=tick, direction_rad=angle)
                    stream.write(json.dumps(record, allow_nan=False, separators=(",", ":")) + "\n")
    summary = []
    for group in TICKS if args.seed is None else ["random"]:
        for name in NAMES:
            total = hits[group, name]
            print(f"{group!s:>6}   {name:10} {total}/{args.trials}")
            summary.append(
                {"push_tick": group, "policy": name, "passed": total, "trials": args.trials}
            )
    (folder / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
