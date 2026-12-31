# Five tabletop tasks · simulation protocol

This protocol applies to the [JEPA challenge](https://x.com/Trinkle23897/status/2137792253796175998) and its [follow-up](https://x.com/Trinkle23897/status/2138187184964256041). It uses the [organizer’s interpretation of generalization](https://x.com/Trinkle23897/status/2138156935421755597) as additional changes to object starts. We test a public reconstruction. Only the original organizer can determine challenge credit.

## What counts

- Score the same Python file on all five tasks. Count the exact UTF-8 bytes on disk including imports, whitespace and final LF. The challenge target here is at most 5,000 bytes. Our additional target is **under 999 bytes**. Run `wc -c extras/jepa/policy.py`.
- The file contains all our decisions, object recognition, constants, task selection and motion sequences. Neither policy gets demonstration data or a neural controller. Cheng’s program calls scikit-learn for geometric clustering. Our policy imports only NumPy. The byte count excludes libraries, the shared sensor and actuator API, scene generation, physics, judging, logging and visualization. It measures decision code alone.
- Both run through the unchanged [LV Robotics Lab cheng-contact-1 reconstruction](https://github.com/LV-Robotics-Lab/awesome-heuristic-learning/blob/a0ea35d2f5fbd01f08cec4f05432681a5c0fe1fc/tools/code2jepa/CHENG.md). [fixture.py](fixture.py) verifies all five upstream file hashes, including [Cheng’s recovered program](https://github.com/LV-Robotics-Lab/awesome-heuristic-learning/blob/a0ea35d2f5fbd01f08cec4f05432681a5c0fe1fc/docs/lab/cheng/play.py.txt). The reference loader separately verifies the 999 bytes and SHA-256. Third-party files stay in the local cache under their own terms.
- The API supplies a top-down surface scan at 1 mm spacing, four motion functions and two hints about the task and number of hands. Our entry ignores both hints. No seed, object name, score or simulated joint state enters the decision function. A scan sees the mat and contact geometry. Artwork, grippers and the floor are excluded. This is a depth-based test with distinct tile widths and separate pickup lanes. It does not establish recognition of arbitrary printed letters or performance with real sensors.
- The [motion helper](https://github.com/LV-Robotics-Lab/awesome-heuristic-learning/blob/a0ea35d2f5fbd01f08cec4f05432681a5c0fe1fc/docs/lab/code2jepa/cheng-helpers.py) interpolates targets at 50 Hz. The simulated grippers use position actuators and frictional contact. Each tick advances ten MuJoCo steps of 2 ms. The same solver, geometry, motor limits and contact settings apply to both entries.

## Freeze and sample

1. Keep the 40 published layouts for development. Run `./lab jepa check` to assert the generated scenes equal the upstream scenes and to require 40/40 from each program. Use `./lab jepa lesson` to replay the historical policies. These layouts and development trials are excluded from the headline score.
2. Commit the source, dependencies, judge hashes and this protocol before drawing the master seed. Run `./lab jepa score --trials 1000 --compare --workers 10` with a clean worktree. Omitting `--seed` draws a 64-bit master seed from the operating system. Save it with the Git revision, policy digests, versions and configuration. Reproduce the batch by supplying this number as `--seed`.
3. Draw 1,000 distinct 32-bit layout seeds for each task, without reuse across tasks. Exclude 0–7 and the 1,500 development seeds from Python 3.12’s `random.Random(25).sample(range(8, 2**32), 1500)`. [run.py](run.py) defines the draw order. The JavaScript adapter temporarily registers each new seed with the public eight-layout list and calls the unchanged [scene generator](https://github.com/LV-Robotics-Lab/awesome-heuristic-learning/blob/a0ea35d2f5fbd01f08cec4f05432681a5c0fe1fc/docs/lab/code2jepa/cheng-scene.js). This extension beyond the public presets is our test design.
4. For each start, run both policies in fresh physics on the generated layout. Then give **each loose body** a separate 15 mm horizontal translation at a uniformly sampled angle, including the distractor marker. Repeat both programs on that paired layout. Directions are reproducible from the task and layout seed. Keep all orientations, targets, fixtures, object dimensions, force timing and gravity unchanged. The cube is judged relative to its new starting point. A pair shares a layout and counts once in each condition.
5. Require **at least 990/1,000 in every one of the ten groups** for our policy. Report the reference on the identical groups. Count exceptions, timeouts and failures. Keep the complete first batch. Any revision requires a new freeze and a fresh batch. Do not pool groups to reach the threshold.

## What the judge checks

All tasks need at least five final unloaded ticks in a valid pose after release. A solver warning fails the trial. The [native evaluator](https://github.com/LV-Robotics-Lab/awesome-heuristic-learning/blob/a0ea35d2f5fbd01f08cec4f05432681a5c0fe1fc/tools/code2jepa/cheng-native.py) specifies the full contact, tilt, height and stability checks.

| Task | Required result |
| --- | --- |
| `letters` | Lift each tile under grip above 55 mm, then place J E P A flat in their slots within 8.5 mm and 0.103 radians. |
| `push` | Same, with a 20 ms force on J at tick 29. J must move more than 4 mm within ten ticks. |
| `cube` | Turn the upper layer by −90° within 0.08 radians. Both hands must maintain the required contacts for at least eight samples during the turn. Keep the core upright within 12 mm. |
| `marker` | Grip and lift the left marker above 90 mm and finish with both ends inside the cup, sufficiently upright. A second marker is a distractor. |
| `bud` | Lift both earbuds above 55 mm under grip. Seat both upright within 6 mm of their targets. Touch the hinged lid with the pads and close it to within 0.08 radians. |

## Records and limits

Each batch writes `manifest.json`, `summary.json` and `trials.jsonl.gz`. Each compressed line records one trial with policy, condition, layout seed and starting poses in meters and radians. Successful execution also logs the judge’s measurements, scans and command names. Errors retain the exception and count as failures. The test estimates performance on these layouts. Arbitrary push timing, interchangeable tile widths, sensor noise, new shapes and physical robots are outside its scope.
