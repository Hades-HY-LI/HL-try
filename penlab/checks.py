"""Compare local replay metrics and verify the article's archived results."""

import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from .experiments import output
from .sim import Settings, simulate
from .source import REPO, REV, ROOT


def _drop(cfg):
    return simulate(cfg).summary


def check_replay():
    reference = ROOT / "results" / "pen" / "reference"
    config = json.loads((reference / "config.json").read_text())
    setups = [Settings(**row) for row in config["conditions"]]
    folder = output("replay-check", setups)
    with ProcessPoolExecutor(max_workers=min(os.cpu_count() or 1, 6)) as pool:
        for cfg in setups:
            name = f"{cfg.policy}-{cfg.diameter_mm:g}mm"
            expected = (reference / f"{name}.txt").read_text().splitlines()[:-1]
            trials = [replace(cfg, seed=cfg.seed + i, trials=1) for i in range(cfg.trials)]
            matches = 0
            with (folder / f"{name}.jsonl").open("w") as log:
                for record, line in zip(pool.map(_drop, trials), expected, strict=True):
                    seed, turns, _, _, outcome = line.split()
                    record["match"] = (
                        record["seed"] == int(seed)
                        and abs(record["turns"] - float(turns)) <= 0.005001
                        and record["passed"] == (outcome == "PASS")
                    )
                    matches += record["match"]
                    print(json.dumps(record), file=log, flush=True)
            print(
                f"{name} · {matches}/{len(expected)} agree with the saved Mac results", flush=True
            )


def archive():
    """Run appendix A.3 against a temporary checkout, without large model files."""
    folder = output("article-records", [])
    with TemporaryDirectory() as tmp:

        def git(*args):
            subprocess.run(
                ["git", *args], cwd=tmp, check=True, env={**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"}
            )

        git("init", "--quiet")
        git("fetch", "--quiet", "--depth", "1", f"https://github.com/{REPO}.git", REV)
        git("checkout", "--quiet", "--detach", REV)
        for script in ("verify.py", "go/replay.py"):
            report = subprocess.check_output([sys.executable, "-E", "-s", script], cwd=tmp)
            (folder / (Path(script).stem + ".txt")).write_bytes(report)
            print(report.decode(), end="")
