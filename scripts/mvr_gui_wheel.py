"""Assemble an isolated development-test wheel, never publish or mutate source.

Run after the locked frontend build. Build in an isolated staging directory,
verify exact frontend payloads in the wheel, and retain only the test wheel.
"""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile


def assemble(output: Path):
    root = Path(__file__).resolve().parents[1]
    dist = root / "gui" / "dist"
    if not (dist / "index.html").is_file() or not (dist / "assets").is_dir():
        raise RuntimeError("Build frontend assets before assembling the GUI wheel")
    files = sorted(p for p in dist.rglob("*") if p.is_file())
    if any(p.is_symlink() for p in dist.rglob("*")):
        raise RuntimeError("Unexpected redirected frontend asset")
    expected = {"contextcanon/data/gui/" + p.relative_to(dist).as_posix(): p.read_bytes()
                for p in files}
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    if list(output.glob("*.whl")):
        raise RuntimeError("Use an empty wheel output directory")
    with tempfile.TemporaryDirectory(prefix="cc-gui-wheel-") as tmp:
        stage = Path(tmp)
        shutil.copytree(root / "src", stage / "src",
                        ignore=shutil.ignore_patterns("__pycache__", "*.egg-info", "*.pyc"))
        shutil.copy2(root / "pyproject.toml", stage / "pyproject.toml")
        assets = stage / "src" / "contextcanon" / "data" / "gui"
        if assets.exists():
            shutil.rmtree(assets)
        shutil.copytree(dist, assets)
        subprocess.run([sys.executable, "-m", "build", "--wheel", "--outdir",
                        str(output), str(stage)], check=True)
    wheels = list(output.glob("*.whl"))
    if len(wheels) != 1:
        raise RuntimeError("Expected one development-test wheel")
    with ZipFile(wheels[0]) as wheel:
        entries = [n for n in wheel.namelist() if n.startswith("contextcanon/data/gui/") and not n.endswith("/")]
        if len(entries) != len(expected) or set(entries) != set(expected):
            raise RuntimeError("Packaged frontend file set differs from locked build")
        for name, content in expected.items():
            if wheel.read(name) != content:
                raise RuntimeError("Packaged frontend bytes differ: " + name)
    print(f"Verified {len(expected)} exact GUI assets in {wheels[0].name}", flush=True)
    return wheels[0]


if __name__ == "__main__":
    assemble(Path(sys.argv[1]))
