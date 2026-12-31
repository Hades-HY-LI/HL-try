# What the second look buys us

Watch the green **J**. On layout 3 the simulator pushes it 11.30 mm just after the gripper starts to move. That is farther than the allowed placement error of 8.5 mm.

| Layout 3, identical force | Where J landed | Result | Replay |
| --- | ---: | --- | --- |
| One scan per approach, v2 | 16.47 mm from its target | 3 of 4 in place | [Watch the miss](media/push-v2-3-0mm.mp4) |
| Two scans per approach, final | 1.59 mm from its target | 4 of 4 in place | [Watch the correction](media/push-ours-3-0mm.mp4) |

The files are simulated replays at 2× speed. You can repeat the experiment with the following commands. The first intentionally reports a failure. Run the lines separately.

```sh
./lab jepa demo --task push --seed 3 --policy v2
./lab jepa demo --task push --seed 3 --trace
./lab jepa lesson
```

## How to read the trace

One **tick** lasts 20 milliseconds. `C` captures a surface scan. `m` moves the gripper, `Z` sets its height, `G` changes its half-opening and `A` turns the first wrist. Coordinates are in millimeters and angles are in radians. The trace also shows judge-only object coordinates after `q=` so we can diagnose errors. The policy cannot read those.

On this start the controller measures J at about (−135.71, 85.55) at tick 24. At tick 29 the push begins. At tick 38 the gripper has reached the old location and looks again. J is now at about (−136.04, 96.85). The gripper corrects its target and descends at tick 46.

The key edit in [v3](history/v3.py) repeats **look, aim, move** twice before closing the jaws. On the eight push layouts, [v2](history/v2.py) and v3 differ only by this loop and its indentation. The extra 20 bytes took push success from 0/8 to 8/8. We kept this feedback when shortening the program.

## What happened during development

We used Codex to inspect outcomes and edit Python between runs. The [999-byte program](https://x.com/cheng_zhenglin/status/2137841881212150237) and fixture were available during development. This is a reference-informed exercise. No LLM, neural policy or demonstration data is needed to run it. A repeatable prompt for the exercise is “Keep every decision in play. Try all five tasks. Inspect the first failing trace, change the smallest relevant piece of code, compare identical starts and keep failures.”

| Snapshot | Bytes | Letters | Push | Cube | Marker | Earbuds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [v1](history/v1.py) | 707 | 0/8 | 0/8 | 8/8 | 8/8 | 0/8 |
| [v2](history/v2.py) | 725 | 8/8 | 0/8 | 8/8 | 8/8 | 8/8 |
| [v3](history/v3.py) | 745 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| [v4](history/v4.py) | 717 | 8/8 | 8/8 | 7/8 | 8/8 | 8/8 |
| [Final](policy.py) | 697 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |

1. **v1 had two different problems.** NumPy’s `min` shadowed Python’s built-in function, so `key=len` raised an exception. The 90 mm carry height also interfered with the open earbud case. Some trials seated both buds and still left the lid open.
2. **v2 sorted groups by area and carried at 125 mm.** This cleared the lid. We separately tried the 125 mm carry with the original tray center and it passed 8/8. The push still defeated the original approach.
3. **v3 repeated the measurement.** Both tile tasks use the same code, whether a push comes or not.
4. **v4 shared pickup code and dropped both task hints.** It passed 2,000 practice trials. Yet fixed layout 0 put the cube at exactly (0, 0). Python treated its center `0j` as false and took the wrong branch. This is why the lesson can print a NumPy warning. The exception counts as a failed trial.
5. **The final version identifies the other three scenes first.** It handles the cube last, so a centered cube is valid. It also reuses the tray floor center and places the four letters at symmetric offsets. These changes saved 48 bytes relative to v3.

[All 200 lesson records](results/lesson/trials.jsonl.gz) · [Summary including errors](results/lesson/summary.json) · [Evaluation rules](protocol.md)

## Read the compact program

The [entire policy](policy.py) is 22 lines. A surface scan stores each visible point as `x + y*1j`. The real part is left/right and the imaginary part is front/back. For example, `x(30)` asks for points 30 mm above the table, `.p` gives their positions and `.c` gives their average. The `:=` operator stores a value and tests it in one expression.

- **Lines 3–6** take a scan and define two helpers. `r` estimates an angle from the outline. Centering the points removes position. Raising the centered points to the fourth power makes the four edges of a box contribute to the same direction. Dividing the angle by four gives an orientation up to quarter turns. The marker uses the second power for its long axis. `d` lowers, grips, lifts, carries, releases and retreats.
- **Lines 7–13** detect the target mat at height zero. Points above it in the pickup half are already ordered by horizontal coordinate. A gap larger than 4 mm separates neighboring tiles. Each tile is 30 mm deep. Their widths increase from J to E to P to A, so the smallest remaining visible area identifies the next tile. After each placement the tile is outside the pickup half. The gripper always closes across the 30 mm side. Fixed slot spacing comes from the fixture.
- **Lines 14–17** find the tray floor at 4 mm. The two earbud heads are at 31 mm, on opposite sides of the table’s midline. After seating both, the gripper sweeps the lid shut.
- **Lines 18–19** pick the left marker and tilt it upright over the cup rim, sensed at 233 mm. This replaces the reference’s intermediate waypoint with a higher lift.
- **Lines 20–22** use the top surface of the 54 mm cube to align two grippers. One braces the base while the other turns the top a quarter turn.

Try changing `for _ in 0,1:` to `for _ in (0,):` on a practice branch. Compare `letters` and `push` with the same seed. The simulator runs from scratch each time. Once you have inspected a layout, use it for practice and draw fresh seeds for your own claims.
