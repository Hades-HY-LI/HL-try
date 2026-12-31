"""Fetch the published evaluator, both policies and the scene, with fixed hashes."""

from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache" / "unitree"
REV = "0a8b3111993b4d71584fcee4a73641dab42c0d54"
REPO = "Trinkle23897/beating-neural-nets"
HASHES = {
    "eval.py": "9130a1f182bdc7e12cc4635c536236ebbe925ad14209e1d6a874ff2af6d86205",
    "365b.py": "03f54aafa3c4c2de609832a572a0e46242929403bbbad74af00d6ce09f8cab3b",
    "365b-thick.py": "856e02999b8ace66e52a9cb970f21fcc03d5f7cbc7e811b0c8d4696e3ff6c19e",
    "scene.npz": "04d32013c179d2f3272e0d4bb07e473465a25f9193ab30be94ae449903fd22cc",
}


def prepare(folder=CACHE):
    folder.mkdir(parents=True, exist_ok=True)
    for name, expected in HASHES.items():
        dest = folder / name
        if dest.exists() and sha256(dest.read_bytes()).hexdigest() == expected:
            continue
        host = (
            "media.githubusercontent.com/media"
            if name.endswith(".npz")
            else "raw.githubusercontent.com"
        )
        print(f"Fetching {name} from {REPO}…", flush=True)
        with urlopen(f"https://{host}/{REPO}/{REV}/unitree/{name}", timeout=45) as r:
            data = r.read(5_000_000)
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Checksum mismatch for {name}. Refusing to use this file.")
        dest.write_bytes(data)
