# Reproduction record

[Evaluation rules](../docs/protocol.md) · [Camera lesson](../docs/lesson.md) · [Setup](../docs/setup.md)

## Pen spinning

The [original CPU evaluator](https://github.com/Trinkle23897/beating-neural-nets/blob/0a8b3111993b4d71584fcee4a73641dab42c0d54/unitree/eval.py) ran unmodified on an arm64 Mac with Python 3.12.16, MuJoCo 3.15.0 and NumPy 2.2.6. See [the saved configuration](pen/reference/config.json) for the source revision, SHA-256 values and all settings. Seeds are consecutive from 845230 through 845357 in each condition.

| Pen and grip | Passed | Hit floor before 1 s | Other failures | Original output | Replay details |
| --- | ---: | ---: | ---: | --- | --- |
| 16 mm, original | 111/128 | 13 | 4 | [Text](pen/reference/original-16mm.txt) | [JSONL](pen/replay/original-16mm.jsonl) |
| 17.6 mm, original | 113/128 | 12 | 3 | [Text](pen/reference/original-17.6mm.txt) | [JSONL](pen/replay/original-17.6mm.jsonl) |
| 17.6 mm, adjusted | 118/128 | 7 | 3 | [Text](pen/reference/adjusted-17.6mm.txt) | [JSONL](pen/replay/adjusted-17.6mm.jsonl) |

All 42 failed trials across the three conditions hit the floor. The thicker pen did slightly better with the original grip here, while [the article](https://trinkle23897.github.io/beating-neural-nets/#en-appendix-unitree) reported a decline on different starts. Avoid drawing a directional conclusion from a difference of two drops.

### What changed on the same 128 thick-pen starts?

| Original → adjusted | Count |
| --- | ---: |
| Pass → pass | 108 |
| Fail → pass | 10 |
| Pass → fail | 5 |
| Fail → fail | 5 |

The net gain is 5/128, about 3.9 percentage points. The adjusted grip exceeded 90% on these simulations. This does not demonstrate a reliable advantage on new pens or on a real hand.

- **A recovery.** Seed 845268, [original](../docs/media/original/trial.json) and [adjusted](../docs/media/adjusted/trial.json). Both first touched the pen at 0.285 s. The original lost it at 0.945 s. The adjusted grip lasted the full minute.
- **A regression.** Seed 845298. The original passed. With the adjusted grip, 28.98 effective turns preceded a floor hit at 56.905 s. A short clip can hide a late failure.

### Evidence and reproduction

- The first scored run and lesson variants were frozen at [f27281e](https://github.com/Hades-HY-LI/HL-try/commit/f27281ee1e2e8869bd7c41f08f048b04e9aa1a78). We later corrected an auxiliary first-touch timestamp by 5 ms to reflect MuJoCo’s pre-integration contact data. This did not change the policy, scoring rule or outcomes.
- From a clean checkout of [71e5ec3](https://github.com/Hades-HY-LI/HL-try/commit/71e5ec37af9be08db31e81926b6946b21c6e52b0) we reran the official benchmark and got byte-identical text logs. We also reran [practice](pen/practice) and [held-out](pen/held-out) trials. All 144 results matched their initial pass/fail and turn counts. Those JSONL files include the corrected timestamps.
- `./lab crosscheck` runs our replay physics against the saved Mac results, using up to six CPU processes. A match requires the same seed, identical outcome and agreement within half the last printed decimal place, allowing for the saved six-decimal replay precision. All **384/384** matched on this Mac. [Replay configuration](pen/replay/config.json)
- `./lab test` also compares a few drops to the upstream evaluator **on your machine**. It helps distinguish differences across computers from mistakes in the replay code.
- Each JSONL line is one complete drop summary. Times are seconds from release. A null floor time means no floor contact. The 3D view samples recorded poses every 20 ms. Contact and floor timestamps use the finer 5 ms physics grid.
- The [three-second original clip](../docs/media/original/simulation.mp4) and [six-second adjusted clip](../docs/media/adjusted/simulation.mp4) were rendered with `./lab video --seed 845268 --diameter 17.6 --policy original --seconds 3` and the same command with `--policy adjusted --seconds 6`. The GIF pairs their first three seconds.

## Other examples

The [11-task run](../extras/mujoco/README.md) executed all 2,816 episodes. Outcomes and step counts agreed with the Linux reference on 2,796. Exact scores also agreed on 1,395. The separate [HalfCheetah comparison](../extras/mujoco/results/halfcheetah.csv) matched all five published pairs byte for byte.

Run `./lab archive` to fetch a temporary, pinned Git checkout and execute the author's two standard-library checks. [verify.txt](archive/verify.txt) reports Atari and MuJoCo score checks, vision predictions or summaries, and Go counts. [replay.txt](archive/replay.txt) checks archived Go moves and scores, including unresolved games. This covers the 6,144 main held-out Go games plus the separate rating records. It does not re-create training, play new matches or execute the Atari players.
