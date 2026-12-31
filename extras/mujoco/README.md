# Beyond the hand · 11 simulated control tasks

Try balancing a pole, moving a puck or walking. These CPU examples run
[Jiayi Weng’s MuJoCo benchmarks](https://trinkle23897.github.io/beating-neural-nets/#en-appendix-mujoco)
with the published [EnvPool policies](https://github.com/sail-sg/envpool/blob/v1.4.0/envpool/mujoco/gym/heuristic.py).
Each policy reads observations and the step number, then chooses motor commands.
No neural controller, model download, GPU or physical robot is involved.

## Start with three trials

Run from the repository root on macOS or Linux with [uv](https://docs.astral.sh/uv/getting-started/installation/).
The first run creates an isolated environment and downloads roughly 450 MB.
Expect text and a spreadsheet-friendly CSV, with no graphics window.

~~~sh
uv run --python 3.12 extras/mujoco/run.py InvertedPendulum-v5 --episodes 3
~~~

Look for `mean 1000.0000` and three `finished` trials. A **trial** starts with a
fresh reset. The **seed** determines that starting state. The [cart gets one point](https://gymnasium.farama.org/environments/mujoco/inverted_pendulum/#rewards)
for each step that the pole stays upright, up to 1,000. Other tasks use
their own scoring rules, so compare scores within one task.

Replace `InvertedPendulum-v5` with any name in the table below. `--episodes N`
uses the first N starts from 60,040,000 through 60,040,255. The default is 256.
Run the full set with

~~~sh
uv run --python 3.12 extras/mujoco/run.py all11
~~~

Open `runs/mujoco/all11-256.csv`. It includes every seed, total score, steps,
final outcome and an `exact` flag. A value of `1` means the score, step count
and outcome all match the [published episode](https://github.com/Trinkle23897/beating-neural-nets/blob/0a8b3111993b4d71584fcee4a73641dab42c0d54/results/mujoco-episodes.csv).
For example, a missed push can have `exact=1` if it also missed in the original
run with the same score and duration. Repeat runs replace the file for the same
task and trial count. Copy it before testing changes.

## What we measured

The [full Mac run](results/all11-256.csv) used macOS arm64, Python 3.12.16,
EnvPool 1.4.0, NumPy 2.2.6 and Gymnasium 1.2.3. Both mean columns use 256 trials.
All 11 local means and match counts also agreed with a separate run of the
[original evaluator](https://github.com/Trinkle23897/beating-neural-nets/blob/0a8b3111993b4d71584fcee4a73641dab42c0d54/env/mujoco_eval.py)
on this Mac. The reference comes from Linux x86-64.

| Task | Mac mean | Reference mean | Exact / 256 |
| --- | ---: | ---: | ---: |
| Ant-v5 | 6,496.4759 | 6,572.7927 | 0 |
| HalfCheetah-v5 | 14,716.6016 | 14,720.1834 | 0 |
| Hopper-v5 | 3,793.7661 | 3,793.7661 | 64 |
| Humanoid-v5 | 9,716.8075 | 9,716.8075 | 256 |
| HumanoidStandup-v5 | 393,579.0802 | 393,579.0802 | 255 |
| InvertedDoublePendulum-v5 | 9,359.8717 | 9,359.8751 | 0 |
| InvertedPendulum-v5 | 1,000.0000 | 1,000.0000 | 256 |
| Pusher-v5 | −24.7487 | −24.7472 | 52 |
| Reacher-v5 | −3.2896 | −3.2896 | 256 |
| Swimmer-v5 | 378.9853 | 378.9853 | 256 |
| Walker2d-v5 | 7,407.9815 | 7,406.4996 | 0 |

**Why keep every episode?** Step count and outcome agreed for 2,796 of 2,816
episodes. Adding exact numerical score agreement reduced that to 1,395. Some
differences mattered for behavior. Ant ended early 14 times on the Mac and six
times in the reference. Seed 60040024 ran all 1,000 steps here and stopped at
797 in the reference. Floating-point calculations can vary across platforms.
We have not isolated the cause for this seed.

## A separate five-start HalfCheetah comparison

~~~sh
uv run --python 3.12 extras/mujoco/run.py compare5
~~~

This runs the author's [two fixed controllers](https://github.com/Trinkle23897/beating-neural-nets/blob/0a8b3111993b4d71584fcee4a73641dab42c0d54/env/halfcheetah.py)
in Gymnasium on seeds 100–104, without online planning. Read the printed means
in order, older controller then newer controller. Our [five pairs](results/halfcheetah.csv)
matched the [archived five pairs](https://github.com/Trinkle23897/beating-neural-nets/blob/0a8b3111993b4d71584fcee4a73641dab42c0d54/results/halfcheetah.csv)
byte for byte, averaging **4,785.30** and **14,921.29**. Fresh results go to
`runs/mujoco/halfcheetah.csv`. The simulator, seeds and number of starts differ
from the 11-task experiment.

## Which environment runs what?

- The 11 tasks use EnvPool’s bundled MuJoCo 3.11.0. On Linux x86-64 the script
  sets `NPY_DISABLE_CPU_FEATURES=AVX512F` before importing NumPy, as in the
  article. Apple silicon skips that setting.
- `compare5` also needs Gymnasium’s MuJoCo extra and the Python package
  `mujoco==3.6.0`. The uv command installs both for you. Keep this environment
  separate from the pen demo, which uses a different MuJoCo version.
- [run.py](run.py) fetches the reference CSV or the two five-start Python files
  on first use. It checks SHA-256 against pinned values before using them and
  caches them under `.cache/bench/`. The 11-task loop uses the same
  `policy.evaluate(seeds)` call as the article and adds per-trial logging.

If you already have Python 3.12 and prefer pip, run the following once from
the repository root. The final install is only needed for `compare5`.

~~~sh
python3.12 -m venv .venv-bench
.venv-bench/bin/python -m pip install envpool==1.4.0 numpy==2.2.6 gymnasium==1.2.3
.venv-bench/bin/python extras/mujoco/run.py all11
.venv-bench/bin/python -m pip install 'gymnasium[mujoco]==1.2.3' mujoco==3.6.0
.venv-bench/bin/python extras/mujoco/run.py compare5
~~~
