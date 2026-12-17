"""One dedicated Hugging Face GPU sandbox per agent run. No local Blender fallback."""

from __future__ import annotations

import fcntl
import json
import shlex
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

GPU = Path(__file__).resolve().parent / "gpu"
IMAGE = "python:3.12-bookworm"
BLENDER = "/opt/blender/blender"
FLAVORS = ("l4x1", "t4-small", "a10g-small")
REMOTE = "/work"
INFO_ARGS = (["-v"], ["--version"], ["-h"], ["--help"])

# Run the same inventory on both sides. Never copy links or hidden state.
INVENTORY = """
import hashlib, json
from pathlib import Path
files = {}
for path in Path(".").rglob("*"):
    if any(part.startswith(".") for part in path.parts) or path.is_symlink() or not path.is_file():
        continue
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    files[str(path)] = digest.hexdigest()
print(json.dumps(files))
"""


def sandbox_api():
    try:
        from huggingface_hub import Sandbox, get_token
    except ImportError:
        sys.exit("Install the GPU client with python -m pip install -r harness/requirements.txt")
    if not get_token():
        sys.exit("Sign in with 'hf auth login' or set HF_TOKEN for Hugging Face Jobs.")
    return Sandbox


def prepare(box, flavor):
    print(f"HF GPU sandbox {box.id} ({flavor}) — preparing Blender", flush=True)
    box.files.upload(GPU / "setup.sh", "/tmp/setup.sh")
    box.files.upload(GPU / "probe.py", "/tmp/probe.py")
    box.run(["bash", "/tmp/setup.sh"], timeout=480)
    result = box.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1",
                      "-P", "/tmp/probe.py", "--", "--cycles-device", "CUDA"], timeout=300)
    marker = next((line for line in result.stdout.splitlines() if line.startswith("CITADELLE_GPU ")), None)
    if not marker or box.files.stat("/tmp/citadelle-probe.png").size == 0:
        raise RuntimeError("GPU probe failed. Stopping before the agent starts.")
    info = json.loads(marker.split(" ", 1)[1])
    print(f"Blender {info['blender']} CUDA render passed on {', '.join(info['devices'])}.", flush=True)
    return {"backend": "hf-jobs", "flavor": flavor, "image": IMAGE, **info}


@contextmanager
def gpu_session(flavor, workdir):
    # A foreground command can outlast the SDK's default ten-minute idle timeout.
    with sandbox_api().create(image=IMAGE, flavor=flavor, idle_timeout="50m",
                              env={"NVIDIA_VISIBLE_DEVICES": "all", "NVIDIA_DRIVER_CAPABILITIES": "compute,utility,graphics"},
                              forward_hf_token=False, labels={"project": "citadellebenchmark"}) as box:
        info = prepare(box, flavor)
        with tempfile.TemporaryDirectory(prefix="citadelle-") as folder:
            shim = Path(folder) / "blender"
            command = [sys.executable, "-I", str(Path(__file__).resolve()), box.id, str(workdir.resolve()), folder]
            shim.write_text('#!/bin/sh\nexec ' + shlex.join(command) + ' "$@"\n')
            shim.chmod(0o700)
            yield info, folder


def smoke_test(flavor):
    """Test the same executable and transfers the agent will use, in an empty folder."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "build.py").write_text(
            "import bpy, os\n"
            "bpy.ops.export_scene.gltf(filepath=os.path.abspath('scene.glb'), export_format='GLB')\n"
        )
        with gpu_session(flavor, root) as (_, folder):
            subprocess.run([str(Path(folder) / "blender"), "-b", "--python-exit-code", "1",
                            "-P", "build.py"], cwd=root, check=True, timeout=300)
            if (root / "scene.glb").read_bytes()[:4] != b"glTF":
                raise RuntimeError("Blender did not return a GLB")
            print("Remote script upload, GLB export and download passed.")


def checked_path(root, name):
    rel = PurePosixPath(name)
    if not rel.parts or rel.is_absolute() or any(p.startswith(".") for p in rel.parts):
        raise ValueError(f"Invalid sandbox output path {name!r}")
    path = root / rel
    if path.resolve() != path:
        raise ValueError(f"Refusing a symlink in {name!r}")
    return path


def remote_files(box):
    raw = box.run(["python", "-I", "-c", INVENTORY], cwd=REMOTE, timeout=90).stdout
    return json.loads(raw)


def invoke(box, root, args):
    """Synchronize this submission only. Return changed files even after script errors."""
    cwd = Path.cwd().relative_to(root)
    if args in INFO_ARGS:
        result = box.run([BLENDER, *args], check=False, timeout=30)
        print(result.stdout, end="")
        print(result.stderr, end="", file=sys.stderr)
        return result.exit_code if result.exit_code is not None else 1

    local = json.loads(subprocess.check_output([sys.executable, "-I", "-c", INVENTORY], cwd=root))
    before = remote_files(box)
    for name in before.keys() - local.keys():
        checked_path(root, name)
        box.files.delete(f"{REMOTE}/{name}")
    for name, digest in local.items():
        if before.get(name) != digest:
            box.files.upload(checked_path(root, name), f"{REMOTE}/{name}")
    remote_cwd = str(PurePosixPath(REMOTE) / cwd)
    if cwd.parts:
        box.files.mkdir(remote_cwd)
    argv = [arg.replace(str(root), REMOTE) for arg in args]
    if "--cycles-device" in argv:
        i = argv.index("--cycles-device")
        argv[i + 1:i + 2] = ["CUDA"]
    else:
        if "--" not in argv:
            argv.append("--")
        argv.extend(["--cycles-device", "CUDA"])
    result = box.run([BLENDER, *argv], cwd=remote_cwd, timeout=2700, check=False,
                     on_stdout=sys.stdout.write, on_stderr=sys.stderr.write, capture_output=False)
    for name, digest in remote_files(box).items():
        if local.get(name) == digest:
            continue
        path = checked_path(root, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        box.files.download(f"{REMOTE}/{name}", path)
    return result.exit_code if result.exit_code is not None else 1


if __name__ == "__main__":
    # Serialize overlapping Blender invocations so their downloads never race.
    root = Path(sys.argv[2])
    with (Path(sys.argv[3]) / "blender.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with sandbox_api().connect(sys.argv[1]) as box:
            args = sys.argv[4:]
            code = invoke(box, root, args)
            if code == 0 and args not in INFO_ARGS:
                (Path(sys.argv[3]) / "invoked").touch()
            sys.exit(code)
