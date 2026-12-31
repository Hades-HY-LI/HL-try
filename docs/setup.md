# Setup and settings

[Home](../README.md) · [First experiment](lesson.md) · [Evaluation rules](protocol.md)

## What runs where

The CPU solves the motion and contacts. Your browser draws a replay of the simulated rigid bodies using WebGL 2. The data stays on your computer. The local server listens only on 127.0.0.1. You can run scored experiments without the browser or a display.

| Component | Purpose |
| --- | --- |
| Python 3.12 | Runs the controller and evaluator. The recorded Mac runs used 3.12.16. |
| NumPy 2.2.6 | Creates repeatable drops and measures the motion. |
| MuJoCo 3.15.0 | Simulates gravity, joints and contacts. |
| uv and [uv.lock](../uv.lock) | Keep the package versions isolated. The shell launcher uses project-local installation and cache paths. |
| [Pinned simulator files](../penlab/source.py) | One archive holds both hand-and-pen scenes. Two small programs and the original scorer are fetched separately. No Git LFS step is needed. |
| Pillow 11.3.0 and imageio-ffmpeg 0.6.0 | Optional. The video command installs these to add captions and encode the MP4. |

### One-command setup on macOS and Linux

From the repository directory, run `./lab`. With no usable Python and pip, install [uv](https://docs.astral.sh/uv/getting-started/installation/) first. On a Mac with Homebrew you can use `brew install uv`. With the shell launcher, `.venv/` is the isolated environment, `.bootstrap/` can hold uv itself, and `.cache/` holds downloads. Once setup succeeds, ordinary pen simulations can run offline.

### Windows or direct uv

Open a terminal inside the repository. With WinGet you can install uv using `winget install --id=astral-sh.uv -e`. Open a new terminal and try the following commands individually.

```sh
uv run --frozen python lab.py setup
uv run --frozen python lab.py run
uv run --frozen python lab.py
uv run --frozen python -m unittest discover -s tests -v
uv run --frozen --extra video python lab.py video
```

The launcher and browser were tested on an Apple silicon Mac. Windows is a suggested path and has not been verified here. Direct uv may use its user-level cache. The optional EnvPool tutorials have separate [macOS and Linux instructions](../extras/mujoco/README.md).

### Already have Python 3.12?

You can use a fresh virtual environment instead of uv. The shell commands below are for macOS or Linux. These pin the two direct simulation dependencies. Use the locked setup above for the complete dependency set.

```sh
python3.12 -m venv .venv-manual
.venv-manual/bin/python -m pip install numpy==2.2.6 mujoco==3.15.0
.venv-manual/bin/python lab.py setup
.venv-manual/bin/python lab.py run
.venv-manual/bin/python lab.py
```

## Settings

Edit [settings.toml](../settings.toml) with a plain text editor. Keep text inside quotes. Numbers need no quotes. Save changes and run `./lab run` or restart the browser server. Browser adjustments are temporary. **Reset** restores the values loaded at startup. Example buttons load the published physics settings.

| Name | Default | What it does |
| --- | --- | --- |
| `seed` | 845230 | Chooses the random start and sensor noise. Use a whole number from 0 to 4,294,967,295. Repeat it when comparing two grips. |
| `trials` | 1 | Consecutive seeds for `run`, from 1 to 10,000 trials. The final seed must also be in range. The browser and video use one drop. |
| `policy` | `"original"` | `original` uses the 16 mm grip. `adjusted` uses the published thick grip. `blind` always starts the loop at the same point. `height` only uses height. `mine` loads your own edits. |
| `diameter_mm` | 16 | Choose 16 or 17.6 millimetres. The thicker pen uses the other published scene. Its 230 mm length and default 35 g mass stay fixed. |
| `height_cm` | 0 | Height of the pen center above the floor. Zero draws a uniform height between 35 and 65 cm. A value in that range fixes the height while preserving random orientation and camera errors. |
| `mass_g` | 35 | Pen mass from 10 to 100 grams. Rotational inertia changes in proportion to mass at the same size. |
| `gravity_scale` | 1 | Multiplier on Earth gravity from 0.2 to 2. A smaller value leaves more time before the catch. |
| `friction_scale` | 1 | Multiplier from 0 to 2 on resistance inside the finger joints. It does not change the pen surface. |

The hand has a fixed wrist. The simulation takes a step every 5 ms and issues a command every 20 ms. These times, the 60-second duration and the 10-turn target stay fixed so comparisons use the same rule. The replay speed and camera angle change only what you see.

## Useful commands

```sh
./lab setup
./lab run --seed 845268 --diameter 17.6 --policy original
./lab run --seed 845268 --diameter 17.6 --policy adjusted
./lab run --seed 123 --trials 10 --policy mine
./lab video --seed 845268 --diameter 17.6 --policy adjusted --seconds 6
./lab crosscheck
```

Command-line options override the matching settings for one invocation. `reproduce`, `lesson` and `crosscheck` ignore the settings file to protect their fixed comparisons. `video` scores the whole drop first. Choose 1–60 seconds to export the beginning of it. Generated MP4s are silent, labeled simulation and rendered at 25 frames per second.

## Troubleshooting

- **No browser opened.** Copy the printed URL into a browser on the same machine. Use the numeric address as printed. The server checks the host and origin.
- **Port is busy.** Stop the previous server with Ctrl+C or use `./lab serve --port 8766`.
- **WebGL unavailable.** Try an up-to-date browser with hardware acceleration. `./lab run`, `./lab reproduce` and `./lab lesson` work without WebGL.
- **Video rendering fails.** MP4 export requires a working graphics context. On a headless Linux machine with an EGL driver, try `MUJOCO_GL=egl ./lab video`. The browser replay does not need a server-side graphics context.
- **Download or checksum error.** Check access to PyPI and GitHub, including raw.githubusercontent.com and media.githubusercontent.com. Retry `./lab setup`. The downloader verifies the exact file before using it. A 132-byte scene is a Git LFS pointer and cannot simulate a drop.
- **Different scores.** Compare seed, policy, simulator versions and settings, then run `./lab test`. The article’s video used a different sample. Small differences in contact calculations can change subsequent motion.
