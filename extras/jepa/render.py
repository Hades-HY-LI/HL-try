"""Replay actual MuJoCo poses after scoring. All markings are for the viewer."""

import math
from itertools import pairwise
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np
from imageio_ffmpeg import write_frames
from PIL import Image, ImageDraw, ImageFont

# Title, azimuth, elevation, vertical span and center height in meters.
VIEWS = {
    "letters": ("Arrange J E P A", 90, -64, 0.335, 0.04),
    "push": ("Recover after a push", 90, -64, 0.335, 0.04),
    "cube": ("Turn the top layer", 115, -39, 0.195, 0.06),
    "marker": ("Stand the marker in the cup", 95, -24, 0.55, 0.22),
    "bud": ("Pack the earbuds and close the lid", 97, -48, 0.30, 0.069),
}
COLORS = ("62e6c0", "65bafe", "d599fd", "ffd16b")
# Tile-local strokes in mm. Local +Y points up when yaw is zero.
GLYPHS = {
    "J": [[(-5, 9), (6, 9)], [(3, 9), (3, -5), (0, -9), (-4, -9), (-7, -6)]],
    "E": [[(6, 9), (-6, 9), (-6, -9), (6, -9)], [(-6, 0), (4, 0)]],
    "P": [[(-5, -9), (-5, 9), (3, 9), (6, 6), (6, 2), (3, -1), (-5, -1)]],
    "A": [[(-7, -9), (0, 9), (7, -9)], [(-4, -2), (4, -2)]],
}


class _Recorder:
    """Forward every call untouched, including the evaluator's ten-step batches."""

    def __init__(self):
        self.poses = []

    def __getattr__(self, name):
        return getattr(mj, name)

    def mj_step(self, model, data, **kwargs):
        if not self.poses:
            self.poses.append(data.qpos.copy())
        mj.mj_step(model, data, **kwargs)
        self.poses.append(data.qpos.copy())


def _vec(values):
    return " ".join(map(str, values))


def _color(hex_rgb, alpha=1):
    return _vec([*(v / 255 for v in bytes.fromhex(hex_rgb)), alpha])


def _label(parent, letter, x, y, z, ink, radius):
    for path in GLYPHS[letter]:
        points = [(x + a / 1000, y + b / 1000, z) for a, b in path]
        for a, b in pairwise(points):
            ET.SubElement(
                parent,
                "geom",
                type="capsule",
                fromto=_vec((*a, *b)),
                size=str(radius),
                rgba=_color(ink),
                mass="0",
            )


def _replay_model(scene):
    # A separate model for drawing only. The controller never sees this XML.
    root = ET.fromstring(scene["xml"])
    world = root.find("worldbody")
    ET.SubElement(root, "statistic", extent=".65", center="0 0 .09")
    ET.SubElement(
        world,
        "light",
        type="directional",
        pos="0 0 .65",
        dir=".32 .48 -1",
        diffuse=".55 .55 .55",
        specular=".05 .05 .05",
    )
    for geom in world.iter("geom"):
        name = geom.get("name")
        ink = "d7e7f4"
        if name == "floor":
            geom.set("size", "0 0 .01")
            # Separate the two coplanar drawing surfaces under the tiles.
            geom.set("pos", "0 0 -.0005")
            ink = "23394e"
        elif name.startswith(("L", "R")):
            ink = "ff7c40" if name.startswith("L") else "56c8ff"
            if name.endswith("arm"):
                ink = "e0e9f6"
        elif name.startswith("tile"):
            ink = COLORS["JEPA".index(name[-1])]
        elif name.startswith(("barrel0", "head", "stem")):
            ink = COLORS[0]
        elif name in ("guide", "liner", "layer", "bottom"):
            ink = "101f31"
        elif name.startswith(("tray", "cup")):
            ink = "7da7c2"
        geom.set("rgba", _color(ink, 0.27 if name.startswith("cup") else 1))
    if scene["task"] in ("letters", "push"):
        for piece in scene["pieces"]:
            letter = piece["name"]
            tile = world.find(f"body[@name='{letter}']")
            _label(tile, letter, 0, 0, 0.015, "0c1b30", 0.0019)
            _label(world, letter, *piece["goal"], 0.0001, "71849a", 0.0012)
    if scene["task"] == "cube":
        # A contrasting corner keeps a quarter turn visible even head-on.
        for part, z in (("core", -0.009), ("face", 0.018)):
            body = world.find(f".//body[@name='{part}']")
            for i in range(4):
                for u in (-0.018, 0, 0.018):
                    pos = [0.027, u, z]
                    size = [0.0003, 0.008, 0.008 if part == "face" else 0.017]
                    pos[0] *= 1 if i < 2 else -1
                    if i % 2:
                        pos[:2], size[:2] = pos[1::-1], size[1::-1]
                    ET.SubElement(
                        body,
                        "geom",
                        type="box",
                        pos=_vec(pos),
                        size=_vec(size),
                        rgba=_color(COLORS[i]),
                        mass="0",
                    )
        for x in (-0.018, 0, 0.018):
            for y in (-0.018, 0, 0.018):
                ink = "ff6e36" if x < 0 and y < 0 else "e4ebf6"
                ET.SubElement(
                    body,
                    "geom",
                    type="box",
                    pos=_vec([x, y, 0.027]),
                    size=".008 .008 .0003",
                    rgba=_color(ink),
                    mass="0",
                )
    model = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    model.vis.headlight.ambient[:] = 0.52
    model.vis.headlight.diffuse[:] = 0.23
    model.vis.headlight.specular[:] = 0
    model.vis.global_.offwidth = 960
    model.vis.global_.orthographic = 1
    model.vis.global_.ipd = 0
    return model


def _telemetry(scene, d, tick, verdict):
    task = scene["task"]
    if task == "cube":
        return f"Top turn    {math.degrees(d.qpos[-1]):.1f}°"
    if task == "bud":
        return f"Lid opening    {abs(math.degrees(d.qpos[-1])):.1f}°"
    if task == "marker":
        tilt = math.asin(np.clip(abs(d.body("pen0").xmat[7]), 0, 1))
        return f"Marker angle    {math.degrees(tilt):.1f}°"
    if task == "push":
        event = scene["pushes"][0]
        letter = scene["pieces"][event["index"]]["name"]
        if tick <= event["tick"]:
            return f"Waiting for push on {letter}"
        if tick <= event["tick"] + 10:
            return f"Push on {letter}"
        return f"{letter} shifted    {1000 * verdict['shifts'][0]:.1f} mm"
    return f"Jaw gap    {1000 * sum(d.qpos[5:7]):.0f} mm"


def record(native, scene, play, path):
    """Score once, then replay every fourth 50 Hz pose at 25 fps (2x)."""
    capture = _Recorder()
    verdict = native.trial(scene, play, capture)
    task = scene["task"]
    title, azimuth, elevation, span, height = VIEWS[task]
    model = _replay_model(scene)
    d = mj.MjData(model)
    camera = mj.MjvCamera()
    mj.mjv_defaultFreeCamera(model, camera)
    camera.azimuth, camera.elevation = azimuth, elevation
    camera.lookat[:] = [0, 0, height]
    title_font, font, tag = [ImageFont.load_default(size=n) for n in (30, 20, 16)]
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = write_frames(
        str(path),
        (960, 640),
        fps=25,
        codec="libx264",
        quality=8,
        pix_fmt_out="yuv420p",
        macro_block_size=1,
    )
    total = len(capture.poses) - 1
    with mj.Renderer(model, height=480, width=960) as renderer:
        stream.send(None)
        try:
            for tick in [*range(0, total, 4), total]:
                d.qpos[:] = capture.poses[tick]
                mj.mj_forward(model, d)
                renderer.update_scene(d, camera=camera)
                for eye in renderer.scene.camera:
                    eye.frustum_bottom = -span / 2
                    eye.frustum_top = span / 2
                frame = Image.new("RGB", (960, 640), "#0e1d2b")
                frame.paste(Image.fromarray(renderer.render()), (0, 80))
                draw = ImageDraw.Draw(frame)
                draw.text((28, 40), title, font=title_font, anchor="lm", fill="white")
                draw.text(
                    (930, 40),
                    "MUJOCO    /    SIMULATION    /    2x",
                    font=tag,
                    anchor="rm",
                    fill="#68dfc1",
                )
                draw.rectangle((0, 560, round(960 * tick / total), 563), "#68dfc1")
                draw.text((28, 602), f"{tick / 50:.2f} s", font=font, anchor="lm", fill="white")
                draw.text(
                    (180, 602),
                    f"Gripper height    {d.qpos[2] * 1000:.0f} mm",
                    font=font,
                    anchor="lm",
                    fill="#c5d3e3",
                )
                draw.text(
                    (510, 602),
                    _telemetry(scene, d, tick, verdict),
                    font=font,
                    anchor="lm",
                    fill="#c5d3e3",
                )
                if tick == total:
                    result, color = (
                        ("PASS", "#68dfc1") if verdict["passed"] else ("FAIL", "#ff8850")
                    )
                    draw.text((930, 602), result, anchor="rm", fill=color, font=font)
                stream.send(frame.tobytes())
            for _ in range(20):
                stream.send(frame.tobytes())
        finally:
            stream.close()
    return verdict
