# HL Try · Teach a simulated hand to spin a pen

[中文入门](docs/zh.md) · [First experiment](docs/lesson.md) · [JEPA in 697 bytes](extras/jepa/) · [Settings](settings.toml) · [Results](results/README.md) · [Contribute](CONTRIBUTING.md)

A pen drops toward a robotic hand. The hand gets **one look**. Can a short Python program catch the pen and keep it spinning for a minute?

Try it on a laptop with Python and MuJoCo, a physics simulator. No robot, NVIDIA GPU, neural controller, API key or robotics experience required. This is a hands-on reproduction of [Jiayi Weng’s pen experiment](https://trinkle23897.github.io/beating-neural-nets/#en-appendix-unitree).

![Two MuJoCo simulations of seed 845268. The original grip on the left loses the thicker pen. The adjusted grip on the right keeps spinning.](docs/media/grips.gif)

**Same drop, different grip.** With a 17.6 mm pen, the original grip hit the floor at 0.945 s. The adjusted grip completed 30.74 effective turns in 60 s. These clips show the opening seconds of simulation. [Original MP4](docs/media/original/simulation.mp4) · [Adjusted MP4](docs/media/adjusted/simulation.mp4)

## Start here

On **macOS or Linux**, open Terminal and paste these commands. You need Git and either Python 3 with pip or [uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
git clone https://github.com/Hades-HY-LI/HL-try.git
cd HL-try
./lab
```

Already have this folder? Open a terminal inside it and run just `./lab`. If you downloaded a ZIP, unpack it and use `sh lab` inside the folder.

The first run downloads a local Python 3.12 environment if needed, the locked packages, two short policies, the CPU evaluator and a 4.35 MB scene. The launcher uses an existing uv or installs uv 0.14.0 inside `.bootstrap/`. It leaves system Python alone. The browser opens [the local lab](http://127.0.0.1:8765). Leave Terminal open. Press **Ctrl+C** there to stop it.

On **Windows**, install [uv](https://docs.astral.sh/uv/getting-started/installation/), open PowerShell inside the downloaded folder and run `uv run --frozen python lab.py`. For pen commands below, replace `./lab` with `uv run --frozen python lab.py`. See [setup and troubleshooting](docs/setup.md) for video, tests, manual pip setup and headless machines.

## Your first two minutes

1. **Watch the first drop.** The initial seed is `845230`. A seed is a number that repeats a random setup. Drag to rotate the camera. Change replay speed to **0.25×** to watch the catch.
2. **Compare grips.** Click **01 Original grip**, then **02 Adjusted grip**. Both use seed `845268` and the thicker pen. Only the hand commands change.
3. **Find the late failure.** Click **03 Late slip**, then its floor contact time. On our Mac the pen fell at 56.905 s, long after clearing the turn target.
4. **Change one thing.** Reset the settings. Open **Physics settings**, set gravity to `0.8` and run the simulation. Does the first touch happen earlier or later? The recent drops table remembers the settings until you refresh.

The browser scores the full trial first and then plays the recorded motion. **Passing** requires touching the pen, keeping it off the floor for 60 seconds and making at least 10 effective turns without a physics warning. Reversals cancel and a nearly vertical pen earns little credit. [Full scoring rule](docs/protocol.md)

## Where to make changes

| What you want to change | Where to go |
| --- | --- |
| Seed, controller, pen diameter, height, mass, gravity or finger joint friction | The browser’s **Drop settings** panel |
| Defaults for future sessions and number of trials | Edit [settings.toml](settings.toml), save it and restart. [Every setting and unit](docs/setup.md#settings) |
| How the fingers move | Edit [my_policy.py](my_policy.py), choose **My policy** and run again |
| See the eight poses as actual numbers | Run `./lab poses` |
| Learn why a change helped or hurt | [Follow the camera experiment](docs/lesson.md) |

A **policy** is the program that chooses motor commands. **Heuristic learning** here means observing failures, editing the program, then testing the change on the same starts and on fresh starts. The [lesson](docs/lesson.md) includes an edit that made the results worse.

## Reproduce the results

Run commands inside this folder. You can use a second terminal while the browser is open.

```sh
./lab run                      # Score one drop with your settings
./lab reproduce --trials 1     # Quick check of all three published cases
./lab reproduce                # All 384 drops with the original evaluator
./lab lesson                   # Three camera variants on practice and fresh seeds
./lab test                     # Compare local physics with the original evaluator
```

The pen benchmark uses **Python 3.12, NumPy 2.2.6 and MuJoCo 3.15.0** on CPU. The table compares our Mac run against the [article’s separate 1,024-drop evaluation](https://trinkle23897.github.io/beating-neural-nets/#en-appendix-unitree). The seeds and execution environments differ.

| Pen | Policy | This Mac, 128 CPU drops | Article, 1,024 drops |
| --- | --- | ---: | ---: |
| 16 mm | Original | 111/128 · 86.7% | 913/1,024 · 89.2% |
| 17.6 mm | Original | 113/128 · 88.3% | 869/1,024 · 84.9% |
| 17.6 mm | Adjusted | 118/128 · 92.2% | 923/1,024 · 90.1% |

The adjusted grip rescued 10 starts and lost 5 previously successful starts. All 384 replay outcomes and displayed turn counts matched the original CPU scorer on this machine. [Read the complete records, including failures](results/README.md). New scored command-line runs go to `runs/`. The browser is for exploration.

## Five JEPA simulations in 697 bytes

Can a gripper still spell **JEPA** if someone pushes J mid-reach? [Watch the correction](extras/jepa/media/push.gif) or [run all five tasks](extras/jepa/README.md) with `./lab jepa demo --task all`. This optional lab also needs Node.js 22.18 or newer. It uses a separate Python environment.

Our 697-byte decision program and the 999-byte reference each passed 10,000/10,000 trials in a public MuJoCo reconstruction. Each task included 1,000 new starts and 1,000 paired starts with extra position shifts. The gripper uses a height scan and distinguishes tiles by size. [See what failed during development](extras/jepa/lesson.md) · [Check the results](extras/jepa/results/)

**A harder test changed the result.** Randomizing the push time and direction dropped our success rate to 69.5%. An extra 12 bytes let the gripper keep measuring as it descended. The [709-byte version](extras/jepa/descent.py) passed all 1,000 of those same pushes. [Watch the comparison](extras/jepa/late-push.md)

## More from the article

- **[11 other MuJoCo tasks](extras/mujoco/README.md)** including Ant, Hopper and Walker2d. Start with `./lab benchmarks InvertedPendulum-v5 --episodes 3`. The separate environment downloads about 450 MB. Run `./lab benchmarks all11` for 2,816 trials and `./lab benchmarks compare5` for the five-start HalfCheetah comparison.
- **[Archived results](results/archive)** for Atari, vision and Go. Run `./lab archive` to check the recorded scores and replay Go games. These are checks of the author’s records. We did not train new classifiers, run the Atari players or generate new Go matches.

## Credit and scope

[Jiayi Weng’s article](https://trinkle23897.github.io/beating-neural-nets/) and [pinned source](https://github.com/Trinkle23897/beating-neural-nets/tree/0a8b3111993b4d71584fcee4a73641dab42c0d54/unitree) supply the two 365-byte policies, evaluation procedure and compiled scenes based on [Unitree’s Dex5-S project](https://github.com/unitreerobotics/unitree_dex5s_pen_spin/tree/c94e1e8496f743f469d14475475166b14923747c). The launcher verifies [specific file hashes](penlab/source.py) before loading them from `.cache/unitree/`. The 11 other control policies come from [EnvPool](https://github.com/sail-sg/envpool/tree/v1.4.0/envpool/mujoco/gym).

This project adds the local 3D replay, editable experiment, camera lesson, paired evaluation records and beginner guide. Its original code is [MIT licensed](LICENSE). Third-party code and assets keep their own terms. See the [Unitree project notice](docs/licenses/pen-spin.txt) and [robot notice](docs/licenses/robot.txt).

This is **simulation only**. Pen spinning is manipulation. Several additional examples cover locomotion. There has been no hardware test, real-world success measurement, sim-to-real transfer or challenge submission. [Contributions are welcome](CONTRIBUTING.md).
