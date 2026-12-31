"""Instrument the article's CPU experiment for replay and small controlled changes."""

import tomllib
from dataclasses import dataclass, fields
from math import isfinite
from runpy import run_path

import mujoco as mj
import numpy as np

from .source import CACHE, ROOT

HZ = 50
SECONDS = 60
TICKS = HZ * SECONDS
POLICIES = ("original", "adjusted", "blind", "height", "mine")


@dataclass(frozen=True)
class Settings:
    seed: int = 845230
    trials: int = 1
    policy: str = "original"
    diameter_mm: float = 16
    height_cm: float = 0
    mass_g: float = 35
    gravity_scale: float = 1
    friction_scale: float = 1

    @classmethod
    def read(cls):
        return cls(**tomllib.loads((ROOT / "settings.toml").read_text()))

    def __post_init__(self):
        if self.policy not in POLICIES:
            raise ValueError(f"Choose a policy from {', '.join(POLICIES)}")
        for f in fields(self):
            x = getattr(self, f.name)
            if f.type is not str and (type(x) not in (int, float) or not isfinite(x)):
                raise ValueError(f"{f.name} must be a finite number")
        if type(self.seed) is not int or not 0 <= self.seed <= 2**32 - 1:
            raise ValueError("Use an integer seed between 0 and 4294967295")
        if type(self.trials) is not int or not 1 <= self.trials <= 10000:
            raise ValueError("Use 1–10000 whole trials")
        if self.seed + self.trials > 2**32:
            raise ValueError(
                "The final seed must be at most 4294967295. Reduce the starting seed or trial count."
            )
        if self.diameter_mm not in (16, 17.6):
            raise ValueError("diameter_mm must be 16 or 17.6")
        if self.height_cm != 0 and not 35 <= self.height_cm <= 65:
            raise ValueError("height_cm must be 0 (random) or between 35 and 65")
        if not 10 <= self.mass_g <= 100:
            raise ValueError("mass_g must be between 10 and 100")
        if not 0.2 <= self.gravity_scale <= 2 or not 0 <= self.friction_scale <= 2:
            raise ValueError("Use gravity_scale 0.2–2 and friction_scale 0–2")


def load_model(cfg):
    with np.load(CACHE / "scene.npz") as scene:
        model_bytes = scene["mjb" if cfg.diameter_mm == 16 else "mjb_thick"].tobytes()
        m = mj.MjModel.from_binary_path("hand.mjb", {"hand.mjb": model_bytes})
        friction = (
            scene["static"] * cfg.friction_scale,
            scene["dynamic"] * cfg.friction_scale,
            scene["speed"].item(),
        )
    m.opt.gravity *= cfg.gravity_scale
    if cfg.mass_g != 35:
        factor = cfg.mass_g / 1000 / m.body_mass[-1]
        m.body_mass[-1] *= factor
        m.body_inertia[-1] *= factor
        mj.mj_setConst(m, mj.MjData(m))
    return m, friction


def plan(policy, eye, custom_path=None):
    """Only the six camera numbers cross into the controller."""
    filename = "365b-thick.py" if policy == "adjusted" else "365b.py"
    play = run_path(str(CACHE / filename))["play"]
    if policy == "blind":
        # Lesson 1. Always begin at the same point in the published loop.
        intro, loop = play([0, 0, 0, 1, 0, 0])
    elif policy == "height":
        # Lesson 2. Adjust timing from the observed height but ignore direction.
        intro, loop = play([0, 0, eye[2], 1, 0, 0])
    elif policy == "mine":
        intro, loop = run_path(str(custom_path or ROOT / "my_policy.py"))["play"](eye, play)
    else:
        intro, loop = play(eye)
    commands = np.asarray([*intro, *loop], dtype=float)
    if (
        not len(loop)
        or commands.shape != (len(intro) + len(loop), 22)
        or not np.isfinite(commands).all()
    ):
        raise ValueError("Return intro and a nonempty loop, with 22 finite joint angles per row")
    return len(intro), commands


@dataclass
class Trial:
    model: mj.MjModel
    qpos: np.ndarray
    turns: np.ndarray
    summary: dict


def simulate(cfg, custom_path=None):
    """One real minute of simulated time, retaining the pose at each control tick."""
    article = run_path(str(CACHE / "eval.py"))
    m, (static, dynamic, speed) = load_model(cfg)
    d = mj.MjData(m)
    m.dof_frictionloss[:22] = static
    eye = article["drop"](m, d, cfg.seed)
    if cfg.height_cm:
        # Keep the sampled camera errors. Change only the actual world Z and its reading.
        delta = np.array([0, 0, cfg.height_cm / 100 - d.qpos[24]])
        local = np.arctanh(np.array(eye[:3]) * 4) / 4
        eye[:3] = np.tanh(4 * (local + delta @ d.xmat[1].reshape(3, 3))) / 4
        d.qpos[24] = cfg.height_cm / 100
        mj.mj_forward(m, d)

    intro, commands = plan(cfg.policy, eye, custom_path)
    pen = m.ngeom - 1
    radius, half_length = m.geom_size[pen, :2]
    steps = round(1 / (m.opt.timestep * HZ))
    trace = np.empty((TICKS * steps + 1, m.nq))
    trace[0] = d.qpos
    contact_s = None
    warning = False
    step = 0
    for tick in range(TICKS):
        row = tick if tick < intro else intro + (tick - intro) % (len(commands) - intro)
        d.ctrl[::2] = commands[row]
        for _ in range(steps):
            m.dof_frictionloss[:22] = dynamic + (static - dynamic) * np.exp(
                -((d.qvel[:22] / speed) ** 2)
            )
            mj.mj_step(m, d)
            if d.warning.number.any() or not np.isfinite(d.qpos).all():
                warning = True
                break
            step += 1
            trace[step] = d.qpos
            if contact_s is None:
                for c in d.contact:
                    if c.dist <= 0 and pen in c.geom and all(m.geom_bodyid[c.geom]):
                        # mj_step reports contacts for the pose before integration.
                        contact_s = round((step - 1) * m.opt.timestep, 6)
                        break
        if warning:
            break

    trace = trace[: step + 1]
    # Signed projected area makes reversals cancel and discounts upright spins.
    x, y, z = article["axis"](trace[:, 25:]).T
    bottom = trace[:, 24] - half_length * abs(z) - radius * np.sqrt(np.maximum(0, 1 - z * z))
    hits = np.flatnonzero(bottom <= 0)
    floor_s = round(float(hits[0] * m.opt.timestep), 6) if len(hits) else None
    increments = x[:-1] * y[1:] - y[:-1] * x[1:]
    if len(hits):
        increments[max(0, hits[0] - 1) :] = 0
    turns = np.abs(np.r_[0, increments.cumsum()]) / (2 * np.pi)
    final = 0.0 if warning else float(abs(increments.sum()) / (2 * np.pi))
    reason = "pass"
    if warning:
        reason = "physics warning"
    elif contact_s is None:
        reason = "no contact"
    elif floor_s is not None:
        reason = "hit floor"
    elif final < 10:
        reason = "too few turns"
    summary = {
        "seed": cfg.seed,
        "policy": cfg.policy,
        "diameter_mm": cfg.diameter_mm,
        "release_cm": round(float(trace[0, 24]) * 100, 4),
        "contact_s": contact_s,
        "floor_s": floor_s,
        "turns": round(final, 6),
        "passed": reason == "pass",
        "reason": reason,
    }
    return Trial(m, trace[::steps].copy(), turns[::steps].copy(), summary)
