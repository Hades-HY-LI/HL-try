# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#   "mujoco==4.2.0", "numpy==2.6.0", "scipy==1.18.1", "scikit-learn==1.10.0",
# ]
# ///
"""Separate diagnostic. Delay the shove by 0–500 ms on the same eight layouts."""

import argparse
import json
from pathlib import Path

import fixture as f
import run

TICKS = (29, 34, 39, 44, 49, 54)
NAMES = ("ours", "reference")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, help="New directory for all 96 verdicts")
    args = cli.parse_args()
    f.prepare()
    run.worker(NAMES)
    scenes = [s for s in run.native.fixtures() if s["task"] == "push"]
    if len(scenes) != 8 or any(s["pushes"][0]["tick"] != TICKS[0] for s in scenes):
        raise ValueError("Unexpected public push schedule")
    args.command, args.workers, args.trials, args.seed, args.shifts = "timing", 1, 8, None, [0]
    folder = run.manifest(NAMES, args)
    metadata = folder / "manifest.json"
    info = json.loads(metadata.read_text())
    info.update(tasks=["push"], ticks=TICKS, layout_seeds=[s["seed"] for s in scenes])
    metadata.write_text(json.dumps(info, indent=2) + "\n")
    print("Push time    Ours    Reference")
    with (folder / "trials.jsonl").open("w") as stream:
        for tick in TICKS:
            hits = dict.fromkeys(NAMES, 0)
            for scene in scenes:
                # Change only the event time, before the trial starts.
                scene["pushes"][0]["tick"] = tick
                for record in run.evaluate((scene, [0])):
                    hits[record["policy"]] += record["passed"]
                    record["push_tick"] = tick
                    stream.write(json.dumps(record, allow_nan=False) + "\n")
            print(
                f"{tick / 50:>6.2f} s     {hits['ours']}/8      {hits['reference']}/8", flush=True
            )


if __name__ == "__main__":
    main()
