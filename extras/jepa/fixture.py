"""Load the public cheng-contact-1 simulator, unchanged, outside the policy."""

import importlib.util
import json
import math
import random
import shutil
import subprocess
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".cache" / "jepa"
REPO = "LV-Robotics-Lab/awesome-heuristic-learning"
REV = "a0ea35d2f5fbd01f08cec4f05432681a5c0fe1fc"
NATIVE = "tools/code2jepa/cheng-native.py"
REFERENCE = "docs/lab/cheng/play.py.txt"
HASHES = {
    NATIVE: "0bdf643ab44059b9a19c9597f1625d9a9744014d880deee3cc2fef15eaf34495",
    REFERENCE: "f34274748530ef92f6d8e7abdb5f6574bacd31a051ed377b9242795296385972",
    "docs/lab/code2jepa/fixture.js": "76942b394678a15809ff5032137234399c0f9fc1fe23c819b62b961284df9e72",
    "docs/lab/code2jepa/cheng-scene.js": "d3003e08b9504d5211a48163a69328ffce5825f738cf68cb0d276ece1629c29f",
    "docs/lab/code2jepa/cheng-helpers.py": "6c5160ee2bbca8ae92ca038cbf72d3d7247da845d0a66d477caee9c0173b116e",
}
TASKS = ("letters", "push", "cube", "marker", "bud")


def prepare():
    if not shutil.which("node"):
        raise SystemExit("Install Node.js 22.18+ from https://nodejs.org/ for the scene generator.")
    for name, digest in HASHES.items():
        dest = CACHE / name
        if dest.is_file() and sha256(dest.read_bytes()).hexdigest() == digest:
            continue
        print(f"Fetching {name} from {REPO}", flush=True)
        with urlopen(f"https://raw.githubusercontent.com/{REPO}/{REV}/{name}", timeout=45) as r:
            data = r.read(100_000)
        if sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected contents for {name}. Stopping before import.")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)


def load():
    spec = importlib.util.spec_from_file_location("native", CACHE / NATIVE)
    native = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(native)
    return native


# The public page lists only eight seeds. Temporarily register the requested
# seed so we can call the identical JS generator for a much larger sample.
GENERATE = """
import {readFileSync} from 'node:fs'
import {layouts} from './docs/lab/code2jepa/fixture.js'
import {chengScene} from './docs/lab/code2jepa/cheng-scene.js'
for (const [task,seed] of JSON.parse(readFileSync(0, 'utf8'))) {
    layouts.push(seed)
    console.log(JSON.stringify(chengScene({task,seed,offset:[0,0]})))
    layouts.pop()
}
"""


def scenes(pairs):
    raw = subprocess.check_output(
        ["node", "--input-type=module", "-e", GENERATE], cwd=CACHE, input=json.dumps(pairs).encode()
    )
    return [json.loads(line) for line in raw.splitlines()]


def shift(scene, mm):
    """Move each loose object once, independently, before creating MjData."""
    if not mm:
        return
    rng = random.Random(f"jepa/{scene['task']}/{scene['seed']}")
    root = ET.fromstring(scene["xml"])
    for piece in scene["pieces"]:
        theta = rng.random() * math.tau
        xyz = piece["p"]
        xyz[0] += mm * math.cos(theta) / 1000
        xyz[1] += mm * math.sin(theta) / 1000
        root.find(f".//body[@name='{piece['name']}']").set("pos", " ".join(map(str, xyz[:3])))
    scene["xml"] = ET.tostring(root, encoding="unicode")
