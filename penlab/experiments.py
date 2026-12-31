"""Save every trial, plus enough context to rerun it."""

import json
import platform
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from datetime import UTC, datetime
from hashlib import sha256

import mujoco
import numpy

from .sim import Settings, load_model, plan, simulate
from .source import CACHE, HASHES, REV, ROOT


def poses():
    """Inspect the motor targets without having to decipher the 365-byte files."""
    model, _ = load_model(Settings())
    # Use one fixed sensor reading so both grips start at the same pose.
    eye = [0, 0, 0, 1, 0, 0]
    a = plan("original", eye)[1][::6].T
    b = plan("adjusted", eye)[1][::6].T
    for label, values in [("Original targets", a), ("Adjusted minus original", b - a)]:
        print(f"\n{label} in radians, each column is 120 ms (fixed camera input)")
        for i, sequence in enumerate(values):
            joint = model.joint(i).name.split("_right_")[-1].removesuffix("_joint")
            numbers = " ".join(f"{v:6.3f}" for v in sequence)
            print(f"{i:2}  {joint:21} {numbers}")
    print(
        f"\n{(a != b).sum()} of {a.size} targets changed. Largest change {abs(b - a).max():.3f} rad."
    )


def revision():
    def git(*args):
        return subprocess.check_output(
            ["git", *args], cwd=ROOT, stderr=subprocess.DEVNULL, text=True
        ).strip()

    try:
        return {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}
    except (OSError, subprocess.CalledProcessError):
        return {"commit": None, "dirty": None}


def output(name, settings):
    now = datetime.now(UTC)
    folder = ROOT / "runs" / f"{now:%Y%m%dT%H%M%S%fZ}-{name}"
    folder.mkdir(parents=True)
    metadata = dict(
        started=now.isoformat(),
        **revision(),
        article=REV,
        sha256=HASHES,
        platform=f"{platform.system()} {platform.machine()}",
        python=platform.python_version(),
        numpy=numpy.__version__,
        mujoco=mujoco.__version__,
        conditions=[asdict(cfg) for cfg in settings],
    )
    if any(cfg.policy == "mine" for cfg in settings):
        source = (ROOT / "my_policy.py").read_bytes()
        metadata["my_policy_sha256"] = sha256(source).hexdigest()
        (folder / "my_policy.py").write_bytes(source)
    (folder / "config.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(f"Saving to {folder.relative_to(ROOT)}", flush=True)
    return folder


def run(cfg, folder):
    wins = 0
    path = folder / f"{cfg.policy}-{cfg.diameter_mm:g}mm.jsonl"
    with path.open("w") as file:
        for seed in range(cfg.seed, cfg.seed + cfg.trials):
            record = simulate(replace(cfg, seed=seed, trials=1), folder / "my_policy.py").summary
            print(json.dumps(record), file=file, flush=True)
            wins += record["passed"]
            print(f"{seed}  {record['turns']:6.2f} turns  {record['reason']}", flush=True)
    print(
        f"{cfg.policy} · {cfg.diameter_mm:g} mm · {wins}/{cfg.trials} passed ({wins / cfg.trials:.1%})"
    )


def reproduce(trials):
    """Three unmodified upstream CPU runs in parallel. Ignore user settings."""
    setups = [
        Settings(diameter_mm=d, policy=p, trials=trials)
        for d, p in [(16, "original"), (17.6, "original"), (17.6, "adjusted")]
    ]
    folder = output("reference", setups)

    def evaluate(cfg):
        name = f"{cfg.policy}-{cfg.diameter_mm:g}mm"
        args = [sys.executable, "eval.py", "--trials", str(trials), "--seed", str(cfg.seed)]
        if cfg.diameter_mm == 17.6:
            args.append("--thick")
        if cfg.policy == "adjusted":
            args.append("365b-thick.py")
        path = folder / f"{name}.txt"
        with path.open("w") as log:
            subprocess.run(args, cwd=CACHE, check=True, stdout=log)
        print(name, path.read_text().splitlines()[-1], flush=True)

    print(f"Running {3 * trials} simulated minutes. You can follow the text files as they grow.")
    with ThreadPoolExecutor(3) as workers:
        list(workers.map(evaluate, setups))


def lesson():
    for name, seed, count in [("practice", 0, 16), ("held-out", 1000, 32)]:
        configs = [
            Settings(seed=seed, trials=count, policy=p) for p in ("blind", "height", "original")
        ]
        folder = output(name, configs)
        for cfg in configs:
            run(cfg, folder)
