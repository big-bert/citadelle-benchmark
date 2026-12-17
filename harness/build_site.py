#!/usr/bin/env python3
"""
Citadelle Benchmark site builder.

Reads   spec/models.json, the PROMPT-*.md files, runs/<subject>/<model>/ (+ meta.json)
Writes  web/data/benchmark-data.json   what the page shows
        web/runs/<subject>/<model>/    only submitted deliverables and a generated thumbnail

Nothing is invented: a model with no run folder is listed as "not run yet".
The figures per run are the ones the reference publishes (cost, time, triangles),
see https://huggingface.co/datasets/cfahlgren1/oneshot-3d-bench
"""

from __future__ import annotations

import json
import shutil
import struct
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = json.loads((ROOT / "spec" / "models.json").read_text(encoding="utf-8"))
WEB = ROOT / "web"
DELIVERABLES = ("build.py", "scene.glb", "render.png", "index.html")


def glb_stats(path: Path) -> dict:
    """Triangles, mesh objects and materials, read from the GLB's own JSON header."""
    try:
        with path.open("rb") as f:
            magic, _version, _length = struct.unpack("<4sII", f.read(12))
            chunk_len, chunk_type = struct.unpack("<I4s", f.read(8))
            if magic != b"glTF" or chunk_type != b"JSON":
                return {}
            gltf = json.loads(f.read(chunk_len))
    except (OSError, ValueError, struct.error):
        return {}

    accessors = gltf.get("accessors", [])
    per_mesh = []
    for mesh in gltf.get("meshes", []):
        tris = 0
        for prim in mesh.get("primitives", []):
            if prim.get("mode", 4) != 4:
                continue
            acc = prim.get("indices", prim.get("attributes", {}).get("POSITION"))
            if acc is not None and acc < len(accessors):
                tris += accessors[acc].get("count", 0) // 3
        per_mesh.append(tris)

    mesh_nodes = [n["mesh"] for n in gltf.get("nodes", []) if "mesh" in n]
    return {
        "triangles": sum(per_mesh[i] for i in mesh_nodes if i < len(per_mesh)),
        "mesh_objects": len(mesh_nodes),
        "materials": len(gltf.get("materials", [])),
        "textures": len(gltf.get("images", [])),
        "animation_clips": len(gltf.get("animations", [])),
    }


def make_thumb(src: Path, dest: Path) -> bool:
    """A light JPEG for the gallery. Needs Pillow; without it the page uses render.png."""
    try:
        from PIL import Image
    except ImportError:
        return False
    try:
        with Image.open(src) as im:
            im = im.convert("RGB")
            im.thumbnail((1400, 1400))
            im.save(dest, "JPEG", quality=86, optimize=True)
        return True
    except OSError:
        return False


def build_subject(subject: dict) -> dict:
    SUBJECT = subject["id"]
    RUNS = ROOT / "runs" / SUBJECT
    WEB_RUNS = WEB / "runs" / SUBJECT

    models = []
    for m in SPEC["models"]:
        entry = {k: m[k] for k in ("slug", "name", "org", "harness", "model_id")}
        entry["harness_label"] = SPEC["harnesses"][m["harness"]]["label"]
        entry["in_reference"] = bool(m.get("in_reference"))
        src = RUNS / m["slug"]
        meta_file = src / "meta.json"
        if not meta_file.is_file() or meta_file.is_symlink() or src.is_symlink():
            entry["run"] = None
            models.append(entry)
            continue

        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        dest = WEB_RUNS / m["slug"]
        dest.mkdir(parents=True)
        for name in DELIVERABLES:
            file = src / name
            if file.is_file() and not file.is_symlink():
                shutil.copyfile(file, dest / name)
        base = f"runs/{SUBJECT}/{m['slug']}"
        have = {f: (dest / f).is_file() for f in DELIVERABLES}
        run = {
            "folder": base,
            "minutes": meta.get("minutes"),
            "cost_usd": meta.get("cost_usd"),
            "cost_basis": meta.get("cost_basis", ""),
            "timed_out": bool(meta.get("timed_out")),
            "started_utc": meta.get("started_utc"),
            "reasoning_effort": meta.get("reasoning_effort"),
            "harness_version": meta.get("harness_version", ""),
            "notes": meta.get("notes", ""),
            "compute": meta.get("compute"),
            "status": meta.get("status", "done" if all(have.values()) else "incomplete"),
            "delivered": have,
            "render": None, "thumb": None, "glb": None, "page": None, "build": None,
        }
        if have["render.png"]:
            run["render"] = f"{base}/render.png"
            run["thumb"] = f"{base}/thumb.jpg" if make_thumb(src / "render.png", dest / "thumb.jpg") else run["render"]
        if have["scene.glb"]:
            run["glb"] = f"{base}/scene.glb"
            run["glb_mb"] = round((src / "scene.glb").stat().st_size / 1e6, 1)
            run.update(glb_stats(src / "scene.glb"))
        if have["index.html"]:
            run["page"] = f"{base}/index.html"
        if have["build.py"]:
            run["build"] = f"{base}/build.py"
        entry["run"] = run
        models.append(entry)

    return {
        "id": SUBJECT,
        "name": subject["name"],
        "short_name": subject["short_name"],
        "prompt": (ROOT / subject["prompt_file"]).read_text(encoding="utf-8").strip(),
        "models": models,
    }


def main() -> None:
    if (WEB / "runs").exists():
        shutil.rmtree(WEB / "runs")
    subjects = [build_subject(sub) for sub in SPEC["subjects"]]

    payload = {
        "schema_version": SPEC["schema_version"],
        "generated_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "reasoning_effort": SPEC["reasoning_effort"],
        "time_limit_minutes": SPEC["time_limit_minutes"],
        "reference": SPEC["reference"],
        "model_count": len(SPEC["models"]),
        "subjects": subjects,
    }
    out = WEB / "data" / "benchmark-data.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Built {out.relative_to(ROOT)}")
    for sub in subjects:
        done = sum(1 for m in sub["models"] if m["run"])
        print(f"  {sub['name']}: {done} of {len(sub['models'])} models have run.")


if __name__ == "__main__":
    main()
