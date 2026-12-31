# JEPA simulation results

[Source frozen before sampling](https://github.com/Hades-HY-LI/HL-try/commit/6fed76b537c44570670dd9a729c3ce99284529eb) · [Protocol](../protocol.md) · [How to run](../README.md)

## Primary evaluation

Both programs passed **1,000/1,000 in each of ten groups**. Each program saw 5,000 different base scenes and their paired 15 mm shifts. This met the predefined 99% per-group target on the reconstructed fixture. These are observed rates under the specified conditions. They do not guarantee perfect performance on future trials.

| Saved run | Programs | Records | Files |
| --- | --- | ---: | --- |
| Held-out comparison | Final and Cheng | 20,000 | [Setup](holdout/manifest.json) · [Counts](holdout/summary.json) · [Every verdict](holdout/trials.jsonl.gz) |
| Public layouts | Final and Cheng | 80 | [Setup](presets/manifest.json) · [Counts](presets/summary.json) · [Every verdict](presets/trials.jsonl.gz) |
| Development replays | Five versions | 200 | [Setup](lesson/manifest.json) · [Counts](lesson/summary.json) · [Every verdict including failures](lesson/trials.jsonl.gz) |

The two public-layout rows reuse starts and overlap in the final program. They contribute zero trials to the held-out score. The [lesson](../lesson.md) explains the failed versions. Every rendered example is public layout 3. The first batch was run without a supplied master seed on macOS arm64 with ten worker processes. All three manifests record an empty Git status. The holdout file has SHA-256 `9ba7967c8a873c416be8f1798fb9adec1028acd7701178989273a66aab00a957`.

## Cost of the shorter code

Both programs use the same callbacks. The new code takes a scene scan plus two scans for every tile, including the first one. The reference takes one initial scan and one correction per tile. We also lift the marker higher before tilting it. Here are the means across both conditions using the simulator’s 50 Hz clock, including the final 40 hold ticks. Elapsed computer time depends on the machine.

| Task | Our scans | Reference scans | Our simulated seconds | Reference simulated seconds |
| --- | ---: | ---: | ---: | ---: |
| Letters | 9 | 5 | 12.404 | 12.782 |
| Push | 9 | 5 | 12.422 | 12.798 |
| Cube | 1 | 1 | 2.830 | 2.830 |
| Marker | 1 | 1 | 4.856 | 4.153 |
| Earbuds | 1 | 1 | 7.011 | 7.012 |

In the 2,000 push trials for each policy, J moved between 10.57 and 11.32 mm. The shared judge requires more than 4 mm. The push starts at tick 29 every time.

## Verify the evidence

From the repository root, `./lab jepa audit` checks the archived policy digests and byte counts, generated seed order, paired starts, individual shifts, randomized push schedules, recorded verdicts and summaries. It also checks that the three random batches cover 11,000 distinct base layouts. This uses standard Python and does not re-simulate. On a machine with Python 3.12 already available, `python3.12 extras/jepa/audit.py` also works offline. The audit is included in the tutorial release after the freeze.

To repeat the physics, use the following command. The seed selects the full batch. For a single replay use a trial's own `seed` with `./lab jepa demo --task push --seed NUMBER --shift-mm 15` and substitute the task and shift from that line.

```sh
./lab jepa score --trials 1000 --compare --workers 10 --seed 8404249096434371782
```

The gzip files are plain JSON Lines after decompression. Here is a short way to print the recorded failures in the development lesson.

```python
import gzip, json

with gzip.open("extras/jepa/results/lesson/trials.jsonl.gz", "rt") as lines:
    for line in lines:
        row = json.loads(line)
        if not row["passed"]:
            print(row["policy"], row["task"], row["seed"], row["reason"])
```

## Follow-up on push timing

The [late-push experiment](../late-push.md) introduces a 709-byte program and two different tests. We kept their scores separate from the primary evaluation. The random pushes used the same starts and forces for all three programs. The five-task rerun drew a separate batch for the 709-byte program. [Frozen follow-up source](https://github.com/Hades-HY-LI/HL-try/commit/8bd7910ed90b3ff4c0419bc4ba5dab2bc1a777fe)

| Run | Trials | Records |
| --- | ---: | --- |
| Initial timing diagnosis on eight presets, two programs | 96 | [Setup](timing/manifest.json) · [Verdicts](timing/trials.jsonl) |
| Replay of six force times on eight presets, three programs | 144 | [Setup](delay/manifest.json) · [Counts](delay/summary.json) · [Verdicts](delay/trials.jsonl.gz) |
| Random positions, directions and times, three programs | 3,000 | [Setup](shove/manifest.json) · [Counts](shove/summary.json) · [Verdicts with failures](shove/trials.jsonl.gz) |
| Fresh normal and shifted starts for the 709-byte variant | 10,000 | [Setup](descent/manifest.json) · [Counts](descent/summary.json) · [Verdicts](descent/trials.jsonl.gz) |
