"""Local browser replay. The server runs physics, the page only displays poses."""

import json
import webbrowser
from base64 import b64encode
from dataclasses import asdict, replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock

import mujoco as mj
import numpy as np

from .sim import HZ, Settings, load_model, simulate
from .source import ROOT

WEB = ROOT / "web"
FILES = {
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/icon.svg": ("icon.svg", "image/svg+xml"),
    "/app.js": ("app.js", "text/javascript"),
    "/hand.js": ("hand.js", "text/javascript"),
}


def meshes(m):
    """Put the hand's collision meshes in local body coordinates, once."""
    hand = []
    for g in range(m.ngeom):
        if m.geom_type[g] != mj.mjtGeom.mjGEOM_MESH:
            continue
        mesh = m.geom_dataid[g]
        start, length = m.mesh_vertadr[mesh], m.mesh_vertnum[mesh]
        rotation = np.empty(9)
        mj.mju_quat2Mat(rotation, m.geom_quat[g])
        vertices = m.mesh_vert[start : start + length] @ rotation.reshape(3, 3).T + m.geom_pos[g]
        start, count = m.mesh_faceadr[mesh], m.mesh_facenum[mesh]
        hand.append(
            {
                "body": int(m.geom_bodyid[g]),
                "pad": "silicone" in m.geom(g).name,
                "vertices": vertices.round(7).ravel().tolist(),
                "faces": m.mesh_face[start : start + count].ravel().tolist(),
            }
        )
    return hand


def replay(cfg):
    trial = simulate(cfg)
    # A separate data object keeps all visualization out of the control loop.
    d = mj.MjData(trial.model)
    frames = np.empty((len(trial.qpos), 24, 7), dtype="<f4")
    for pose, frame in zip(trial.qpos, frames):
        d.qpos[:] = pose
        mj.mj_kinematics(trial.model, d)
        frame[:, :3], frame[:, 3:] = d.xpos[1:], d.xquat[1:]
    return {
        "settings": asdict(cfg),
        "summary": trial.summary,
        "hz": HZ,
        "frames": b64encode(frames.tobytes()).decode("ascii"),
        "turns": trial.turns.round(4).tolist(),
    }


def serve(settings, port, launch):
    defaults = replace(settings, trials=1)
    init = json.dumps(
        {"settings": asdict(defaults), "meshes": meshes(load_model(defaults)[0])}
    ).encode()
    running = Lock()

    class Handler(BaseHTTPRequestHandler):
        def send_data(self, body, mime="application/json", status=200):
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header(
                "Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'"
            )
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get("Host") != host:
                self.send_error(403)
            elif self.path == "/init":
                self.send_data(init)
            elif self.path in FILES:
                name, mime = FILES[self.path]
                self.send_data((WEB / name).read_bytes(), mime)
            else:
                self.send_error(404)

        def do_POST(self):
            if (
                self.path != "/simulate"
                or self.headers.get("Host") != host
                or self.headers.get("Origin") != origin
                or self.headers.get_content_type() != "application/json"
            ):
                return self.send_error(403)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 2048:
                    raise ValueError("Send a small JSON object with your drop settings.")
                cfg = Settings(**json.loads(self.rfile.read(size)))
                with running:
                    data = replay(replace(cfg, trials=1))
                self.send_data(json.dumps(data, allow_nan=False).encode())
            except (ValueError, TypeError, OverflowError, SyntaxError, RuntimeError) as err:
                self.send_data(json.dumps({"error": str(err)}).encode(), status=400)

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        host = f"127.0.0.1:{server.server_port}"
        origin = f"http://{host}"
        print(f"Open {origin} in your browser. Press Ctrl+C here to stop.", flush=True)
        if launch:
            webbrowser.open(origin)
        server.serve_forever()
