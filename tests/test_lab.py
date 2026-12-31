import unittest
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

import mujoco as mj
import numpy as np

from penlab.server import meshes
from penlab.sim import Settings, load_model, plan, simulate
from penlab.source import CACHE, prepare


class LabTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            Settings(seed=2**32 - 1, trials=2)
        for key, x in [
            ("seed", -1),
            ("seed", True),
            ("policy", "../x"),
            ("diameter_mm", 16.1),
            ("height_cm", 34),
            ("trials", 0),
            ("mass_g", 0),
            ("friction_scale", float("nan")),
            ("gravity_scale", 10),
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                Settings(**{key: x})

    def test_one_look(self):
        a, b = [0, 0, 0.1, 1, 0, 0], [0, 0, 0.2, 0, 1, 0]
        for policy in ("original", "adjusted", "blind", "height"):
            intro, commands = plan(policy, a)
            self.assertEqual((intro, commands.shape), (0, (48, 22)))
            self.assertEqual(len(np.unique(commands, axis=0)), 8)
        np.testing.assert_equal(plan("blind", a)[1], plan("blind", b)[1])
        np.testing.assert_equal(plan("height", a)[1], plan("height", a[:3] + b[3:])[1])
        self.assertFalse(np.array_equal(plan("original", a)[1], plan("original", b)[1]))

    def test_custom_snapshot(self):
        with TemporaryDirectory() as directory:
            snapshot = Path(directory) / "my_policy.py"
            snapshot.write_text("def play(eye, original): return [], [[0.125] * 22]")
            intro, commands = plan("mine", [0] * 6, snapshot)
            self.assertEqual(intro, 0)
            np.testing.assert_equal(commands, [[0.125] * 22])

    def test_physics_controls_and_meshes(self):
        m, f = load_model(Settings())
        changed, f2 = load_model(Settings(mass_g=70, gravity_scale=0.7, friction_scale=0.5))
        self.assertAlmostEqual(changed.body_mass[-1], 0.070)
        np.testing.assert_allclose(changed.body_inertia[-1], 2 * m.body_inertia[-1])
        np.testing.assert_allclose(changed.opt.gravity, 0.7 * m.opt.gravity)
        np.testing.assert_allclose(f2[0], 0.5 * f[0])
        self.assertEqual(len(meshes(m)), 47)
        self.assertAlmostEqual(simulate(Settings(height_cm=45)).summary["release_cm"], 45)

    def test_published_evaluator_parity(self):
        article = run_path(str(CACHE / "eval.py"))
        for seed, diameter, policy in [
            (845230, 16, "original"),
            (845239, 16, "original"),
            (845268, 17.6, "original"),
            (845268, 17.6, "adjusted"),
        ]:
            with self.subTest(seed=seed, diameter=diameter, policy=policy):
                cfg = Settings(seed=seed, diameter_mm=diameter, policy=policy)
                trial = simulate(cfg)
                m, friction = load_model(cfg)
                file = "365b.py" if policy == "original" else "365b-thick.py"
                passed, turns = article["evaluate"](
                    m, mj.MjData(m), friction, CACHE / file, seed, None
                )
                self.assertEqual(trial.summary["passed"], passed)
                self.assertAlmostEqual(trial.summary["turns"], turns, places=5)
                self.assertEqual(len(trial.qpos), 3001)
                self.assertEqual(len(trial.turns), len(trial.qpos))
                if seed == 845230:
                    self.assertAlmostEqual(trial.summary["contact_s"], 0.220)


if __name__ == "__main__":
    unittest.main()
