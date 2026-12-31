# Five JEPA tasks in 697 bytes

[中文入门](../../docs/zh.md#jepa) · [Policy](policy.py) · [First lesson](lesson.md) · [Scoring](protocol.md) · [Full results](results/)

A simulated gripper reaches for J. A push moves it **11.3 mm** while the gripper is moving. Can a small Python program notice, correct its aim and spell **JEPA**?

![Simulation at 2× speed. The gripper uses a fresh measurement to recover the displaced J and arrange all four tiles.](media/push.gif)

[Earlier miss](media/push-v2-3-0mm.mp4) · [Successful recovery](media/push-ours-3-0mm.mp4) · [How 20 bytes changed the result](lesson.md)

One [22-line Python program](policy.py) passed **10,000/10,000** simulated trials. The [999-byte reference](https://x.com/cheng_zhenglin/status/2137841881212150237) matched that score on the same starts. Our decision code is 302 bytes smaller (30.2%). The comparison uses LV Robotics Lab’s [public reconstruction](https://github.com/LV-Robotics-Lab/awesome-heuristic-learning/blob/a0ea35d2f5fbd01f08cec4f05432681a5c0fe1fc/tools/code2jepa/CHENG.md). The original simulator and hidden tests were unavailable.

**Which version should I try?** Use the default 697-byte version to study code size. Use [709 bytes](descent.py) for disturbances. In a separate test with 1,000 randomized push times and directions, it recovered 1,000 times. The smaller program recovered 695 times and the reference recovered 825 times. The extra 12 bytes let the gripper keep measuring during descent. [Watch the side-by-side experiment](late-push.md)

## Try it on a laptop

Install [Node.js 22.18 or newer](https://nodejs.org/) for the scene generator. Also have Git and either Python 3 with pip or [uv](https://docs.astral.sh/uv/getting-started/installation/). On macOS or Linux, open Terminal and run the following. Skip the first two lines if you already have the repository open.

```sh
git clone https://github.com/Hades-HY-LI/HL-try.git
cd HL-try
./lab jepa
./lab jepa demo --task all
```

The first command inside the folder runs the letters example on CPU. Look for **PASS**, four placements and nine scans. The second runs all five tasks on layout 3. You can watch the example videos below without installing anything.

The launcher uses uv to create a separate Python 3.12 environment, leaving the pen lab alone. It downloads the [pinned packages](run.py) and verifies [five upstream files](fixture.py) before use. The environment is cached in `.cache/uv/` and the external files in `.cache/jepa/`. You need internet access on first use. There is no API key, robot or neural network setup.

On Windows, install Node and uv. In PowerShell use `uv run --python 3.12 extras/jepa/run.py demo --task all`. For other commands replace `./lab jepa` with `uv run --python 3.12 extras/jepa/run.py`. The two separate tools run with `uv run --no-project --python 3.12 extras/jepa/audit.py` and `uv run --python 3.12 extras/jepa/timing.py`. We tested macOS and Linux. Windows remains unverified.

## Watch and compare

Each row uses 1,000 new layouts. We ran each layout twice per policy. For the second run, every loose object moved an extra **15 mm** in its own random direction before the trial began. For the push task, both runs also include a force on J at 0.58 s. The predeclared requirement was at least 99% in **each** column for **each** task.

| Simulation video | Task key | 697 B · normal | 697 B · shifted | 999 B · normal | 999 B · shifted |
| --- | --- | ---: | ---: | ---: | ---: |
| [Arrange J E P A](media/letters-ours-3-0mm.mp4) | `letters` | 1,000/1,000 | 1,000/1,000 | 1,000/1,000 | 1,000/1,000 |
| [Recover after a push](media/push-ours-3-0mm.mp4) | `push` | 1,000/1,000 | 1,000/1,000 | 1,000/1,000 | 1,000/1,000 |
| [Turn a cube layer 90°](media/cube-ours-3-0mm.mp4) | `cube` | 1,000/1,000 | 1,000/1,000 | 1,000/1,000 | 1,000/1,000 |
| [Put a marker in a cup](media/marker-ours-3-0mm.mp4) | `marker` | 1,000/1,000 | 1,000/1,000 | 1,000/1,000 | 1,000/1,000 |
| [Pack two earbuds and close the lid](media/bud-ours-3-0mm.mp4) | `bud` | 1,000/1,000 | 1,000/1,000 | 1,000/1,000 | 1,000/1,000 |

**What the test establishes.** The policy handles new positions, lane permutations and the fixture’s range of starting rotations. The sensor gives a clean 1 mm overhead height map. The letters are rectangular tiles of different widths. The program can rank their footprints without reading the printed characters. The two programs share sensing, motion interpolation, physics and scoring outside their byte counts. All of our task decisions are in [policy.py](policy.py). This is a manipulation simulation with virtual grippers. Real-world success and performance on other simulators remain unknown.

## Change one thing

```sh
./lab jepa demo --task push --seed 3 --shift-mm 15 --trace
./lab jepa demo --task push --seed 3 --shift-mm 15 --policy reference
./lab jepa demo --task push --seed 3 --push-tick 54 --policy descent
./lab jepa video --task all --seed 3
```

| Option | Meaning |
| --- | --- |
| `--task` | Choose a row above, or `all`. The default is `letters`. |
| `--seed` | In a demo, choose one layout from 0 through 4,294,967,295. Layouts 0–7 are the public examples. For `score` the seed generates a whole batch. Omitting it draws a fresh one. |
| `--shift-mm` | Move each loose object horizontally by this distance in millimeters. Use 0–20 in a demo, or greater than 0 through 20 for a paired score. Defaults are 0 and 15 respectively. |
| `--policy` | Use `ours` (697 bytes, default) or `descent` (709 bytes). A demo or video can also use `reference` or `v1` through `v4`. Early versions preserve bugs. |
| `--push-tick` | With `--task push` in a demo or video, choose when the force begins. Each tick is 20 ms. The default is 29 and the latest is 54. |
| `--trace` | Print each sensor and motion call alongside simulator state for diagnosis. |
| `--trials` | Number of base layouts per task for `score`. The default 20 means 200 simulations for one program. |
| `--compare` | Run the 999-byte reference on the exact same starts. Doubles the trial count. |
| `--workers` | Number of CPU processes for a batch. Try 2 on a smaller laptop. The default is at most 6. |
| `--out` | Save a batch to a new directory or choose a video folder. Defaults live under `runs/jepa/`. |

Video is optional and requires local OpenGL. The [recorder](render.py) replays measured MuJoCo poses, adds labels and colors for viewers and checks the verdict against an unrecorded run. Videos show public layout 3 at 2× speed. The letters, colors and telemetry are added after scoring. If graphics are unavailable, all CPU commands still work.

## Reproduce and contribute

```sh
./lab jepa audit
./lab jepa check
./lab jepa lesson
./lab jepa score --trials 20 --compare
./lab jepa score --trials 1000 --compare --seed 8404249096434371782
```

- **Audit** verifies the archived records with standard Python, without running physics. **Check** compares both programs on the 40 original layouts. **Lesson** shows every version and its mistakes. A warning on v4’s centered cube is expected.
- The short score is for practice. The final line repeats the published 20,000 simulations. [Results and provenance](results/) include the exact Git commit and complete logs.
- Run `./lab jepa timing` to vary the push time on the eight published layouts. Add `--trials 1000` to sample new positions, times and directions. [Follow-up experiment and replication commands](late-push.md)
- To try your own idea, create a branch, edit [policy.py](policy.py) and test on practice starts. Keep all decisions in this one file. Share the smallest failing example, your change, its byte count and a fresh paired evaluation including all failures. [Contribution guide](../../CONTRIBUTING.md)

## Credit

[Jiayi Weng’s challenge](https://x.com/Trinkle23897/status/2137792253796175998) and [follow-up](https://x.com/Trinkle23897/status/2138187184964256041) motivated this experiment. [Zhenglin Cheng](https://x.com/cheng_zhenglin/status/2137841881212150237) supplied the reference program, geometric angle estimation, two-look strategy and motion conventions. [LV Robotics Lab](https://github.com/LV-Robotics-Lab/awesome-heuristic-learning/tree/a0ea35d2f5fbd01f08cec4f05432681a5c0fe1fc/tools/code2jepa) supplied the reconstructed simulator, helpers and judge, drawing on [YQ’s sensor probes](https://github.com/jiayaoqijia/jepa-rgb/tree/4133fbb22bf748aa8a85bb4fb6faa271e5bf0c44/peers).

We replaced clustering with horizontal gaps and area ranking, grasped the constant-width side, removed task hints and shared a transfer routine across tasks. We also added fresh paired layouts, the experiment history, replay renderer and audit. Original project code uses the [MIT license](../../LICENSE). External files retain their own terms. This is a public reproduction exercise with no claim of official ranking or hardware performance.
