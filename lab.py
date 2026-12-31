"""Catch a pen in CPU MuJoCo. Run without arguments to open the interactive lab."""

import argparse
import subprocess
from dataclasses import replace

from penlab import checks, experiments
from penlab.sim import POLICIES, Settings
from penlab.source import prepare


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command")
    browser = commands.add_parser("serve", help="Open the 3D lab (default)")
    browser.add_argument("--port", type=int, default=8765)
    browser.add_argument("--no-open", action="store_true", help="Only print the local URL")
    commands.add_parser("setup", help="Fetch and verify simulation files for offline use")
    ref = commands.add_parser("reproduce", help="Run all three published CPU comparisons")
    ref.add_argument(
        "--trials", type=int, default=128, help="Drops per case. Use 1 for a quick check"
    )
    commands.add_parser("lesson", help="Compare a fixed start, height alone and one camera reading")
    commands.add_parser("poses", help="Read the eight poses as a table of joint targets")
    commands.add_parser("crosscheck", help="Compare all 384 replays to saved Mac scores")
    commands.add_parser(
        "archive", help="Check the article's archived results and replay Go records"
    )
    for name, help_text in [
        ("run", "Score drops from settings.toml"),
        ("video", "Record a simulated drop as an MP4"),
    ]:
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("--seed", type=int)
        cmd.add_argument("--policy", choices=POLICIES)
        cmd.add_argument("--diameter", type=float, choices=(16, 17.6), dest="diameter_mm")
        if name == "run":
            cmd.add_argument("--trials", type=int)
        else:
            cmd.add_argument("--seconds", type=int, default=6, choices=range(1, 61), metavar="1–60")
    args = parser.parse_args()
    if args.command == "archive":
        checks.archive()
        return
    prepare()
    if args.command == "setup":
        print("Both scenes, policies and the evaluator are ready.")
    elif args.command == "reproduce":
        experiments.reproduce(args.trials)
    elif args.command == "lesson":
        experiments.lesson()
    elif args.command == "crosscheck":
        checks.check_replay()
    elif args.command == "poses":
        experiments.poses()
    elif args.command in ("run", "video"):
        overrides = {
            k: v for k, v in vars(args).items() if k not in ("command", "seconds") and v is not None
        }
        cfg = replace(Settings.read(), **overrides)
        if args.command == "video":
            from penlab.video import record

            record(replace(cfg, trials=1), args.seconds)
        else:
            experiments.run(cfg, experiments.output("run", [cfg]))
    else:
        from penlab.server import serve

        serve(Settings.read(), getattr(args, "port", 8765), not getattr(args, "no_open", False))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nLab stopped.")
    except (OSError, ValueError, TypeError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Lab could not start or complete this run. {error}") from None
