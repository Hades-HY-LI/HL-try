"""Optional MP4 export from recorded MuJoCo poses, independent of the browser."""

import json

import mujoco as mj
import numpy as np

from .experiments import output
from .sim import HZ, simulate


def record(cfg, seconds):
    try:
        from imageio_ffmpeg import write_frames
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:
        raise SystemExit("Use ./lab video or uv run --extra video python lab.py video") from exc
    folder = output("video", [cfg])
    trial = simulate(cfg, folder / "my_policy.py")
    (folder / "trial.json").write_text(json.dumps(trial.summary, indent=2) + "\n")
    m = trial.model
    # Only the replay uses these display colors. Physics has already finished.
    for i in range(1, m.ngeom - 1):
        pad = "silicone" in m.geom(i).name
        m.geom_rgba[i, :3] = [0.16, 0.23, 0.30] if pad else [0.81, 0.88, 0.94]
    m.geom_rgba[-1, :3] = [1, 0.27, 0.045]
    m.geom_rgba[0] = [0.065, 0.12, 0.18, 1]
    m.vis.headlight.ambient[:] = [0.52, 0.52, 0.52]
    m.vis.headlight.diffuse[:] = [0.51, 0.51, 0.51]
    width, height = 960, 720
    m.vis.global_.offwidth, m.vis.global_.offheight = width, height
    d = mj.MjData(m)
    cam = mj.MjvCamera()
    mj.mjv_defaultCamera(cam)
    cam.azimuth, cam.elevation = 120, -54
    title = ImageFont.load_default(size=24)
    body = ImageFont.load_default(size=19)
    path = folder / "simulation.mp4"
    stream = write_frames(
        str(path),
        (width, height),
        fps=25,
        codec="libx264",
        quality=8,
        pix_fmt_out="yuv420p",
        macro_block_size=1,
    )
    with mj.Renderer(m, height=height, width=width) as renderer:
        stream.send(None)
        try:
            for i in range(0, min(HZ * seconds, len(trial.qpos)), 2):
                d.qpos[:] = trial.qpos[i]
                mj.mj_forward(m, d)
                drop = max(0, d.qpos[24] - 0.17)
                cam.distance = 0.46 + 1.85 * drop
                cam.lookat[:] = [-0.085, 0, 0.11 + drop * 0.52]
                renderer.update_scene(d, camera=cam)
                frame = Image.fromarray(renderer.render())
                draw = ImageDraw.Draw(frame)
                draw.rectangle((0, 0, width, 64), fill="#0f1c27")
                draw.text((25, 18), "PEN LAB    /    SIMULATION", font=title, fill="#ff8650")
                draw.text(
                    (width - 25, 21),
                    f"Seed {cfg.seed}    /    {cfg.diameter_mm:g} mm    /    {cfg.policy}",
                    anchor="ra",
                    font=body,
                    fill="white",
                )
                draw.rectangle((0, height - 56, width, height), fill="#0f1c27")
                draw.text(
                    (25, height - 40),
                    f"{i / HZ:05.2f} s    /    {trial.turns[i]:.2f} effective turns",
                    font=body,
                    fill="white",
                )
                draw.text(
                    (width - 25, height - 40),
                    "MuJoCo    /    Dex5-S",
                    anchor="ra",
                    font=body,
                    fill="#b4c6d3",
                )
                stream.send(np.asarray(frame).tobytes())
        finally:
            stream.close()
    print(f"Wrote {path.relative_to(path.parents[2])}")
