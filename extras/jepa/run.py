# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#   "mujoco==4.2.0", "numpy==2.6.0", "scipy==1.18.1", "scikit-learn==1.10.0",
#   "pillow==11.3.0", "imageio-ffmpeg==0.6.0",
# ]
# ///
"""Run all five JEPA simulations with the same sensors, motors and judge."""

import argparse
import gzip
import json
import os
import platform
import random
import runpy
import secrets
import subprocess
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path

import fixture as f

for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[key] = "1"

FILES = {
    "ours": f.HERE / "policy.py",
    "descent": f.HERE / "descent.py",
    "reference": f.CACHE / f.REFERENCE,
    **{f"v{i}": f.HERE / f"history/v{i}.py" for i in range(1, 5)},
}
HISTORY = ("v1", "v2", "v3", "v4", "ours")
RUNS = f.ROOT / "runs/jepa"


def program(name, native):
    path = FILES[name]
    if name == "reference":
        return native.program(path)
    return runpy.run_path(str(path))["play"]


def git(*args):
    try:
        return subprocess.check_output(
            ["git", *args], cwd=f.ROOT, stderr=subprocess.DEVNULL, text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None  # A standalone ZIP has no Git metadata.


def manifest(names, args):
    now = datetime.now(UTC)
    folder = args.out or RUNS / now.strftime("%Y%m%d-%H%M%S-%f")
    folder.mkdir(parents=True, exist_ok=False)
    data = {
        "utc": now.isoformat(),
        "command": args.command,
        "commit": git("rev-parse", "HEAD"),
        "git_status": git("status", "--porcelain"),
        "fixture": "cheng-contact-1",
        "upstream": f"{f.REPO}@{f.REV}",
        "sha256": f.HASHES,
        "programs": {},
        "os": platform.system(),
        "arch": platform.machine(),
        "python": platform.python_version(),
        "node": subprocess.check_output(["node", "-v"], text=True).strip(),
        "packages": {p: version(p) for p in ("numpy", "scipy", "mujoco", "scikit-learn")},
        "workers": args.workers,
        "tasks": f.TASKS,
        "trials_per_group": args.trials,
        "master_seed": args.seed,
        "shift_mm": args.shifts,
    }
    for name in names:
        source = FILES[name].read_bytes()
        data["programs"][name] = {"bytes": len(source), "sha256": sha256(source).hexdigest()}
        print(f"{name} · {len(source)} bytes")
    (folder / "manifest.json").write_text(json.dumps(data, indent=2) + "\n")
    print(f"Writing to {folder}", flush=True)
    return folder


def pairs(seed, count):
    """Use distinct 32-bit seeds. Omit the eight presets and development starts."""
    dev = set(random.Random(25).sample(range(8, 2**32), 1500))
    rng = random.Random(seed)
    result = []
    for task in f.TASKS:
        for _ in range(count):
            s = rng.randrange(8, 2**32)
            while s in dev:
                s = rng.randrange(8, 2**32)
            dev.add(s)
            result.append((task, s))
    return result


def worker(names):
    global native, plays
    native = f.load()
    plays = {name: program(name, native) for name in names}


def evaluate(job):
    import mujoco

    scene, shifts = job
    records = []
    for mm in shifts:  # Either [0] or [0, radius]. Each trial builds fresh physics.
        f.shift(scene, mm)
        start = [piece["p"].copy() for piece in scene["pieces"]]
        for name, play in plays.items():
            try:
                verdict = native.trial(scene, play, mujoco)
            except Exception as exc:  # noqa: BLE001 - keep failures in the denominator
                verdict = {
                    "task": scene["task"],
                    "seed": scene["seed"],
                    "passed": False,
                    "reason": "error",
                    "error": f"{type(exc).__name__} {exc}",
                }
            records.append(dict(policy=name, shift_mm=mm, start=start, **verdict))
    return records


def summarize(rows, names, shifts, count):
    scores = {}
    for row in rows:
        key = (row["policy"], row["task"], row["shift_mm"])
        scores.setdefault(key, Counter())[row["reason"]] += 1
        if row["passed"] != (row["reason"] == "ok"):
            raise ValueError("Inconsistent verdict")
    summary = []
    for name in names:
        for task in f.TASKS:
            for mm in shifts:
                hits = scores[name, task, mm]
                if sum(hits.values()) != count:
                    raise ValueError("Incomplete trial group")
                total = hits["ok"]
                summary.append(
                    {
                        "policy": name,
                        "task": task,
                        "shift_mm": mm,
                        "trials": count,
                        "passed": total,
                        "failures": {k: v for k, v in hits.items() if k != "ok"},
                        "meets_99": 100 * total >= 99 * count,
                    }
                )
                print(
                    f"{name:10} {task:8} {mm:4g} mm   {total:4}/{count:<4}   {total / count:7.2%}"
                )
    return summary


def batch(args):
    fixed = args.command != "score"
    if fixed:
        args.seed, args.trials, args.shifts = None, 8, [0]
        names = HISTORY if args.command == "lesson" else ("ours", "reference")
        requests = [(t, i) for t in f.TASKS for i in range(8)]
        originals = f.load().fixtures()
        if f.scenes(requests) != originals:
            raise ValueError("Scene generator differs from upstream on the 40 public layouts")
    else:
        if args.seed is None:
            args.seed = secrets.randbits(64)
        names = (args.policy, "reference") if args.compare else (args.policy,)
        args.shifts = [0, args.shift_mm]
        requests = pairs(args.seed, args.trials)
    folder = manifest(names, args)
    rows = []
    with (
        (folder / "trials.jsonl.gz").open("wb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, compresslevel=6) as stream,
        ProcessPoolExecutor(args.workers, initializer=worker, initargs=(names,)) as pool,
    ):
        for i in range(0, len(requests), 250):
            chunk = requests[i : i + 250]
            worlds = f.scenes(chunk)
            if [(s["task"], s["seed"]) for s in worlds] != chunk:
                raise ValueError("Missing or reordered scene")
            for results in pool.map(evaluate, ((s, args.shifts) for s in worlds), chunksize=2):
                for row in results:
                    stream.write(
                        (json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n").encode()
                    )
                    rows.append(row)
            print(f"Completed {len(rows)} trials", flush=True)
    summary = summarize(rows, names, args.shifts, args.trials)
    (folder / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    if args.command == "check" and any(r["failures"] for r in summary):
        raise SystemExit("One or more public replay checks failed. See the logs.")
    if args.command == "score" and not all(
        r["meets_99"] for r in summary if r["policy"] == args.policy
    ):
        raise SystemExit(f"{args.policy} missed 99% in at least one group. All trials were saved.")


def single(args):
    import mujoco

    engine = f.load()
    play = program(args.policy, engine)
    tasks = f.TASKS if args.task == "all" else [args.task]
    worlds = f.scenes([(t, args.seed) for t in tasks])
    passed = True
    for scene in worlds:
        f.shift(scene, args.shift_mm)
        if args.push_tick is not None:
            scene["pushes"][0]["tick"] = args.push_tick
            print(f"Push at {args.push_tick / 50:.2f} seconds")
        verdict = engine.trial(scene, play, mujoco, args.trace)
        if args.command == "video":
            from render import record

            directory = args.out or RUNS / "video"
            suffix = "" if args.push_tick is None else f"-tick{args.push_tick}"
            path = (
                directory
                / f"{scene['task']}-{args.policy}-{args.seed}-{args.shift_mm:g}mm{suffix}.mp4"
            )
            if record(engine, scene, play, path) != verdict:
                raise ValueError("Recording changed the verdict")
            print(path)
        label = "PASS" if verdict["passed"] else "FAIL"
        print(
            f"MuJoCo simulation · {scene['task']} · {args.policy} · seed {args.seed} · "
            f"{args.shift_mm:g} mm · {label} ({verdict['reason']})"
        )
        print(
            f"{verdict['placed']} placed · {len(verdict['scans'])} scans · {verdict['ticks'] / 50:.2f} seconds"
        )
        if verdict["shifts"]:
            print(f"Push displaced J by {1000 * verdict['shifts'][0]:.2f} mm")
        passed &= verdict["passed"]
    if not passed:
        raise SystemExit(1)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command")
    for command, help_text in (
        ("demo", "Run one simulation, or use --task all"),
        ("video", "Record a simulated MP4 from the scored physics"),
        ("check", "Compare both programs on the 40 public starts"),
        ("lesson", "Replay all five development versions, including failures"),
        ("score", "Draw fresh starts and repeat with each loose object shifted"),
    ):
        sub = commands.add_parser(command, help=help_text)
        if command in ("demo", "video", "score"):
            sub.add_argument("--seed", type=int, default=None if command == "score" else 3)
            sub.add_argument(
                "--shift-mm",
                type=float,
                default=15 if command == "score" else 0,
                help="Extra displacement per object in mm (up to 20)",
            )
        if command != "demo":
            sub.add_argument("--out", type=Path, help="Output directory (new for batches)")
        if command in ("demo", "video"):
            sub.add_argument("--task", choices=(*f.TASKS, "all"), default="letters")
            sub.add_argument("--policy", choices=FILES, default="ours")
            sub.add_argument("--push-tick", type=int, help="For push only, 29 to 54 ticks at 50 Hz")
            sub.add_argument("--trace", action="store_true", help="Print the full motion trace")
        else:
            sub.add_argument("--workers", type=int, default=min(os.cpu_count() or 1, 6))
        if command == "score":
            sub.add_argument("--policy", choices=("ours", "descent"), default="ours")
            sub.add_argument(
                "--compare", action="store_true", help="Also run the 999-byte reference"
            )
            sub.add_argument(
                "--trials", type=int, default=20, help="Starts per task before pairing"
            )
    args = cli.parse_args()
    if not args.command:
        args = cli.parse_args(["demo"])
    if args.command in ("demo", "video") and not 0 <= args.seed < 2**32:
        cli.error("Use a layout seed between 0 and 4294967295")
    if getattr(args, "push_tick", None) is not None and (
        args.task != "push" or not 29 <= args.push_tick <= 54
    ):
        cli.error("Use --push-tick 29 through 54 with --task push")
    if hasattr(args, "shift_mm") and not 0 <= args.shift_mm <= 20:
        cli.error("Shift must be between 0 and 20 mm")
    if args.command == "score" and (not args.shift_mm or not 1 <= args.trials <= 10000):
        cli.error("Use a positive shift and 1 to 10000 trials")
    if getattr(args, "workers", 1) < 1:
        cli.error("At least one worker is required")
    f.prepare()
    if args.command in ("demo", "video"):
        single(args)
    else:
        batch(args)


if __name__ == "__main__":
    main()
