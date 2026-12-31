# Your first contribution

A small, reproducible observation is useful. Examples include a confusing setup instruction, a replay that differs on your laptop, and a controller edit with a surprising failure.

1. Fork this repository on GitHub, clone your fork and create a branch with `git switch -c try-one-change`.
2. Run `./lab test` and open `./lab`. Try the three example drops. The [first experiment](docs/lesson.md) explains the controls and scoring.
3. For a controller change, edit [my_policy.py](my_policy.py). Use your own practice seeds. Choose a separate test range and a success rule before opening test results. Keep the original settings and the scoring code unchanged for a fair comparison.
4. Commit the policy before the final run. Run the two policies on the same seeds, with identical settings. For example, use `./lab run --policy original --seed 20000 --trials 32`, then repeat with `--policy mine`. Once inspected, those seeds are practice data for any further edits.
5. Save the two complete run folders, including failed attempts and both configuration files, under a new folder in `results/` for a reported experiment. Remove unrelated private data. Run `./lab test` and `./lab reproduce --trials 1`.
6. Commit your evidence and open a pull request. Include what failed, what the feedback suggested, the exact code change and what got better or worse. For agent-assisted edits, identify the public tool and model if known and include the task prompt or a short reproducible instruction. Tell us if the model version is unknown.

## Contribute to the five JEPA tasks

For the separate [JEPA lab](extras/jepa/), keep the whole decision program in [policy.py](extras/jepa/policy.py). Run `./lab jepa check` and `./lab jepa score --trials 20 --compare`. Its overhead sensor allows repeat readings. Keep the same upstream motion and sensing helpers. Report the file size including all imports and whitespace. Follow the [JEPA protocol](extras/jepa/protocol.md) for a fresh evaluation. Preserve the original logs in `extras/jepa/results/` and use a new folder for your results.

## Pen lab boundaries

Use explicit code for all control decisions. The camera has one noisy reading at release. Controllers may use that reading, the published grip and their own planned sequence. Do not use neural networks, vendor motion policies, hidden state, answer tables keyed by seed or scoring changes. Explain any new dependencies and cite borrowed ideas. A saved policy file is executable Python. Read contributions before running them.

For a new physical setting, label the comparison as a separate experiment. For a fresh policy search under the author's stricter no-reference rules, use the [isolated upstream task](https://trinkle23897.github.io/beating-neural-nets/#en-appendix-unitree). This tutorial intentionally exposes the reference programs.
