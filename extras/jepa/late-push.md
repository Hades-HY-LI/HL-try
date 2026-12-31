# What if the push comes later?

**With the same 1,000 randomized pushes, 12 extra bytes raised our success rate from 69.5% to 100%.** The 999-byte reference passed 82.5%. All three programs used the same shared sensing and motion callbacks.

![Two MuJoCo simulations of layout 3. Left, J lands outside the allowed pose. Right, extra scans during descent put J on target.](media/late.gif)

**Left, [697 bytes](media/push-ours-3-0mm-tick54.mp4)** · **Right, [709 bytes](media/push-descent-3-0mm-tick54.mp4)**. On this illustrative layout J moves 11.30 mm at 1.08 seconds. Final placement error falls from 16.16 to 1.59 mm. The clips replay measured poses at 2×, holding the last frame of the shorter run.

Run these commands separately. The first demonstrates the failure.

```sh
./lab jepa demo --task push --seed 3 --push-tick 54 --policy ours
./lab jepa demo --task push --seed 3 --push-tick 54 --policy descent
```

Replace `demo` with `video` to save either MP4. Add `--trace` to check when the gripper last measured J.

## Find the failure

The original test pushes the J tile 0.58 seconds into the trial. To find the limits of that result we repeated the same eight public layouts, delaying the force in 0.1 second increments. All 96 original trials, including failures, are in [the diagnostic log](results/timing/trials.jsonl) with the [configuration](results/timing/manifest.json) from [023d0bc](https://github.com/Hades-HY-LI/HL-try/commit/023d0bcbf10dc13b521d0eab48e330ee4cb044bd).

| Force starts | 697 bytes | 999 bytes |
| --- | ---: | ---: |
| 0.58 s | 8/8 | 8/8 |
| 0.68 s | 8/8 | 8/8 |
| 0.78 s | 6/8 | 8/8 |
| 0.88 s | 4/8 | 8/8 |
| 0.98 s | 2/8 | 2/8 |
| 1.08 s | 2/8 | 2/8 |

When J starts close to the gripper, the gripper gets there sooner. On layout 3 the final measurement of J comes at 0.76 seconds. If the force arrives at 0.78 seconds the gripper can close around an off-center tile and leave it outside the allowed placement error. At 1.08 seconds our six failures were placement errors. The reference’s six failures were grip errors.

## Spend 12 bytes to look again on the way down

The [709-byte variant](descent.py) changes two lines of the [697-byte program](policy.py). Instead of approaching the tile twice at 125 mm, it takes a fresh measurement before each move to 125, 105, 85, 65 and 45 mm. Each correction uses the latest position and angle. The sensor loop has no access to the event schedule. It runs identically with or without a push. This costs 21 scans per tile task, up from 9.

```diff
-   for _ in 0,1:
+   for h in range(125,44,-20):
     u=C()(30).y(1).p
     v=sorted(split(u,where(diff(u.real)>4)[0]+1),key=len)[0]
-    m(v.mean(),125,r(v)-p,18)
+    m(v.mean(),h,r(v)-p,18)
```

The new version passed **48/48** on the same six times and eight layouts. The previous program passed 30/48 and Cheng’s passed 36/48. These layouts informed the change. [Full practice replay](results/delay/)

## Separate follow-up protocol

Keep the original score intact. Freeze the variant before drawing two fresh master seeds and retain every result. Use the original judge and shared sensor and motor helpers for all runs.

1. Run `./lab jepa timing` to replay all three programs at the six fixed times. These are development examples.
2. Run `./lab jepa timing --trials 1000` for 1,000 new push layouts with a 15 mm extra shift per object. Sample the force tick uniformly from integers 29 through 54 (0.58–1.08 s) and the horizontal direction uniformly over a full circle. Keep its duration, magnitude and target J unchanged. Compare all three programs on identical starts, directions and times. The target is 990/1,000 for the variant across this distribution.
3. Run `./lab jepa score --policy descent --trials 1000` to test the variant on all five tasks with the [original protocol](protocol.md) and new starts. Require at least 990/1,000 in each of the ten groups.

## Results on fresh starts

We [froze the change and protocol](https://github.com/Hades-HY-LI/HL-try/commit/8bd7910ed90b3ff4c0419bc4ba5dab2bc1a777fe) before drawing the two seeds. The three programs in the table saw identical layouts, force times and directions. An event is applied at the specified time even if the gripper has already started descending.

| Decision program | Success | Grip failures | Pose failures | Scans per trial | Mean simulated duration |
| --- | ---: | ---: | ---: | ---: | ---: |
| [697 bytes](policy.py) | 695/1,000 | 224 | 81 | 9 | 12.39 s |
| [999-byte reference](https://x.com/cheng_zhenglin/status/2137841881212150237) | 825/1,000 | 110 | 65 | 5 | 12.79 s |
| [709 bytes](descent.py) | **1,000/1,000** | 0 | 0 | 21 | 13.70 s |

The extra measurements and moves cost about **1.31 simulated seconds** per attempt compared with our 697-byte program. All three rows include failures in the mean. The simulated clock does not charge for sensor processing. A physical camera or arm could introduce additional latency.

On the separate five-task rerun the 709-byte version passed **1,000/1,000 in each of ten groups**. This rerun used fresh layouts. The random-push test is a separate comparison with a different distribution. Neither test covers a push after the final scan, arbitrary objects, variable force strengths or real robots.

```sh
./lab jepa timing --trials 1000 --seed 17818726752908231944
./lab jepa score --policy descent --trials 1000 --seed 10654209662134366932
./lab jepa audit
```

[Random push records](results/shove/) · [All five tasks](results/descent/) · [See the audit code](audit.py)
