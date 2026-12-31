# What if the push comes later?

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

## Separate follow-up protocol

Keep the original score intact. Freeze the variant before drawing two fresh master seeds and retain every result. Use the original judge and shared sensor and motor helpers for all runs.

1. Run `./lab jepa timing` to replay all three programs at the six fixed times. These are development examples.
2. Run `./lab jepa timing --trials 1000` for 1,000 new push layouts with a 15 mm extra shift per object. Sample the force tick uniformly from integers 29 through 54 (0.58–1.08 s) and the horizontal direction uniformly over a full circle. Keep its duration, magnitude and target J unchanged. Compare all three programs on identical starts, directions and times. The target is 990/1,000 for the variant across this distribution.
3. Run `./lab jepa score --policy descent --trials 1000` to test the variant on all five tasks with the [original protocol](protocol.md) and new starts. Require at least 990/1,000 in each of the ten groups.
