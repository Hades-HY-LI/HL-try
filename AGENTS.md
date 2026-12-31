# HL Try working agreements

- Keep the default path CPU-only. `./lab` runs the local browser lab. `./lab run` runs the same physics without a browser. Keep experimental settings in `settings.toml` and introduce them in the tutorial.
- Keep the pinned article downloads in `penlab/source.py`. Verify their SHA-256 values before use. Downloaded source, environment files and caches stay out of Git. Preserve source and license links.
- The observation boundary is `plan` in `penlab/sim.py`. A policy receives one six-number camera reading. Keep all feedback from scoring, post-release state, the seed and rendering outside the controller. No neural controller, lookup by seed or hidden control inside the environment.
- Use `my_policy.py` for learner edits. Keep the original and adjusted article programs unchanged. Preserve the clean benchmark settings and success criteria in `docs/protocol.md`.
- Run `./lab test` and `./lab reproduce --trials 1` before submitting changes. For physics changes, compare the instrumented simulator with upstream on the same computer. `./lab crosscheck` also compares against archived Mac scores. Record discrepancies.
- `runs/` is scratch output. Keep all failures when promoting a complete run to `results/`. Document the exact commit, configuration and seeds. Keep the 11 EnvPool tasks in `extras/mujoco/` and its isolated environment.
- Label all rendered examples as simulations. Do not infer physical-robot performance from a simulator.
- Keep the optional JEPA lab in `extras/jepa/`. `./lab jepa check` compares the two programs on 40 public layouts. Keep all decisions inside the counted `policy.py`, preserve the shared upstream helpers and judge, and freeze the Git revision before drawing evaluation seeds. See `extras/jepa/protocol.md`.
