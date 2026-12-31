# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#   "envpool==1.4.0",
#   "numpy==2.2.6",
#   "gymnasium[mujoco]==1.2.3",
#   "mujoco==3.6.0",
# ]
# ///
"""Run the article’s MuJoCo policies and keep every episode, including failures."""

import argparse
import csv
import hashlib
import os
import platform
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from statistics import mean
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "runs/mujoco"
REVISION = "0a8b3111993b4d71584fcee4a73641dab42c0d54"
UPSTREAM = f"https://raw.githubusercontent.com/Trinkle23897/beating-neural-nets/{REVISION}"
SHA256 = {
    "results/mujoco-episodes.csv": "ed6767bd36ad9f7327c46ee596be247c338cb412312f8d1b9b8b3bb6fa3c0ed1",
    "env/halfcheetah.py": "ed275a741220bee61738fc1eb1801b3b7b84836bb9717c6a39399a2e00fa5bd9",
    "env/lbg_halfcheetah.py": "b46cfd59a7cd0770229e98dd16e37db8fe2a3168dda97b4d83e7a1bfcae29fa5",
}
TASKS = (
    "Ant-v5",
    "HalfCheetah-v5",
    "Hopper-v5",
    "Humanoid-v5",
    "HumanoidStandup-v5",
    "InvertedDoublePendulum-v5",
    "InvertedPendulum-v5",
    "Pusher-v5",
    "Reacher-v5",
    "Swimmer-v5",
    "Walker2d-v5",
)


def source(name):
    """Keep the small original inputs local, checking them on every use."""
    path = ROOT / ".cache/bench" / REVISION / name
    if path.exists():
        data = path.read_bytes()
    else:
        try:
            with urlopen(f"{UPSTREAM}/{name}", timeout=30) as response:
                data = response.read()
        except OSError as error:
            raise SystemExit(
                f"Could not download {name} from GitHub. Check your connection and retry. {error}"
            ) from error
    if hashlib.sha256(data).hexdigest() != SHA256[name]:
        raise SystemExit(f"Checksum mismatch for {name}. Check the cache at {path}.")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return data


def compare_five():
    """Run the author's unmodified five-start comparison in a clean directory."""
    import mujoco

    if mujoco.__version__ != "3.6.0":
        raise SystemExit("Use this script's separate environment with mujoco==3.6.0.")
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("halfcheetah.py", "lbg_halfcheetah.py"):
            (Path(tmp) / name).write_bytes(source(f"env/{name}"))
        subprocess.run([sys.executable, "-E", "-s", "-B", "halfcheetah.py"], cwd=tmp, check=True)
        target = OUT / "halfcheetah.csv"
        target.write_bytes((Path(tmp) / "runs/halfcheetah.csv").read_bytes())
        print(f"Saved {target}")


def evaluate(selection, episodes):
    # Match the article's Linux NumPy configuration before importing NumPy.
    if platform.system() == "Linux" and platform.machine() == "x86_64":
        os.environ["NPY_DISABLE_CPU_FEATURES"] = "AVX512F"
    from envpool.mujoco.gym import heuristic

    rows = csv.DictReader(source("results/mujoco-episodes.csv").decode().splitlines())
    reference = {
        (r["task"], int(r["seed"])): (float(r["score"]), int(r["steps"]), r["outcome"])
        for r in rows
    }
    seeds = range(60_040_000, 60_040_000 + episodes)
    target = OUT / f"{selection}-{episodes}.csv"
    with target.open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["task", "seed", "score", "steps", "outcome", "exact"])
        for name in TASKS if selection == "all11" else [selection]:
            policy = getattr(heuristic, name.removesuffix("-v5"))()
            trials = policy.evaluate(seeds)
            matches = 0
            for seed, trial in zip(seeds, trials, strict=True):
                if trial.seed != seed:
                    raise RuntimeError(f"Expected seed {seed}, got {trial.seed}")
                result = (trial.score, trial.steps, trial.outcome)
                exact = result == reference[name, seed]
                matches += exact
                writer.writerow([name, seed, *result, int(exact)])
            file.flush()
            average = mean(t.score for t in trials)
            recorded = mean(reference[name, seed][0] for seed in seeds)
            outcomes = dict(Counter(t.outcome for t in trials))
            print(
                f"{name} mean {average:.4f} | reference {recorded:.4f} | "
                f"{matches}/{episodes} exact | {outcomes}",
                flush=True,
            )
    print(f"Saved {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", nargs="?", default="all11", choices=["all11", "compare5", *TASKS])
    parser.add_argument("--episodes", type=int, help="Starts per task, 1 to 256 (default 256)")
    args = parser.parse_args()
    if args.episodes is not None:
        if args.task == "compare5":
            parser.error("compare5 always uses the five seeds 100–104. Omit --episodes.")
        if not 1 <= args.episodes <= 256:
            parser.error("--episodes must be between 1 and 256")
    OUT.mkdir(parents=True, exist_ok=True)
    if args.task == "compare5":
        compare_five()
    else:
        evaluate(args.task, args.episodes or 256)


if __name__ == "__main__":
    main()
