#!/usr/bin/env python3
"""
TapTap Benchmark Blind Grading Server.

Strips model identities, hashes every run with a session salt, shuffles presentation
order, and launches a local browser grading interface so every criterion is scored
strictly blind. Exports de-anonymized scores cleanly into scores/<session>.json.
"""

from __future__ import annotations

import argparse
import hashlib
import http.server
import json
import random
import secrets
import shutil
import socketserver
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SPEC_BENCHMARKS = ROOT / "spec" / "benchmarks.json"
RUNS_DIR = ROOT / "runs"
SCORES_DIR = ROOT / "scores"
SESSION_DIR = ROOT / ".blind_session"
GRADER_HTML = ROOT / "tools" / "grader.html"


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def build_blind_session(reviewer: str, seed: int | None = None) -> dict[str, Any]:
    bench_spec = json.loads(SPEC_BENCHMARKS.read_text(encoding="utf-8"))
    benches = {b["id"]: b for b in bench_spec["benchmarks"]}
    salt = secrets.token_hex(16)
    session_id = datetime.now(timezone.utc).strftime("blind-%Y%m%d-%H%M%S")

    if SESSION_DIR.exists():
        shutil.rmtree(SESSION_DIR)
    images_dir = SESSION_DIR / "images"
    images_dir.mkdir(parents=True, exist_ok=True)

    public_items: list[dict[str, Any]] = []
    key_map: dict[str, dict[str, Any]] = {}

    if RUNS_DIR.exists():
        for meta_path in sorted(RUNS_DIR.glob("*/*/meta_*.json")):
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            b_id = meta["benchmark_id"]
            if b_id not in benches:
                continue
            img_src = meta_path.parent / meta["image_file"]
            if not img_src.is_file():
                continue

            raw_key = f"{salt}:{b_id}:{meta['model_id']}:{meta['run_index']}"
            blind_id = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()[:12]
            blind_filename = f"{blind_id}{img_src.suffix.lower()}"
            shutil.copy2(img_src, images_dir / blind_filename)

            bench = benches[b_id]
            public_items.append(
                {
                    "blind_id": blind_id,
                    "benchmark_id": b_id,
                    "benchmark_name": bench["name"],
                    "city": bench["city"],
                    "country": bench["country"],
                    "prompt": bench["prompt"],
                    "image_url": f"/images/{blind_filename}",
                    "rubric": bench["rubric"],
                }
            )
            key_map[blind_id] = {
                "benchmark_id": b_id,
                "model_id": meta["model_id"],
                "run_index": meta["run_index"],
                "image_sha256": meta.get("image_sha256"),
            }

    rng = random.Random(seed)
    rng.shuffle(public_items)

    manifest = {
        "session_id": session_id,
        "reviewer": reviewer,
        "created_utc": utc_now(),
        "salt_sha256": hashlib.sha256(salt.encode("utf-8")).hexdigest()[:16],
        "items": public_items,
    }
    (SESSION_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (SESSION_DIR / "key.secret.json").write_text(
        json.dumps({"session_id": session_id, "salt": salt, "key_map": key_map}, indent=2),
        encoding="utf-8",
    )
    return manifest


def make_handler(session_id: str, reviewer: str):
    class BlindHandler(http.server.BaseHTTPRequestHandler):
        def _send(self, code: int, content_type: str, body: bytes) -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            if self.path in {"/", "/index.html"}:
                self._send(200, "text/html; charset=utf-8", GRADER_HTML.read_bytes())
                return
            if self.path == "/api/manifest":
                self._send(200, "application/json; charset=utf-8", (SESSION_DIR / "manifest.json").read_bytes())
                return
            if self.path.startswith("/images/"):
                fname = Path(self.path).name
                target = SESSION_DIR / "images" / fname
                if target.is_file():
                    ct = "image/png"
                    if target.suffix == ".webp":
                        ct = "image/webp"
                    elif target.suffix in {".jpg", ".jpeg"}:
                        ct = "image/jpeg"
                    self._send(200, ct, target.read_bytes())
                    return
            self._send(404, "text/plain", b"Not found")

        def do_POST(self) -> None:  # noqa: N802
            if self.path != "/api/submit":
                self._send(404, "text/plain", b"Not found")
                return
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            secret_data = json.loads((SESSION_DIR / "key.secret.json").read_text(encoding="utf-8"))
            key_map = secret_data["key_map"]

            records = []
            for blind_id, entry in payload.get("grades", {}).items():
                if blind_id not in key_map:
                    continue
                truth = key_map[blind_id]
                criteria = {k: (1 if v else 0) for k, v in entry.get("criteria", {}).items()}
                records.append(
                    {
                        "blind_id": blind_id,
                        "benchmark_id": truth["benchmark_id"],
                        "model_id": truth["model_id"],
                        "run_index": truth["run_index"],
                        "image_sha256": truth["image_sha256"],
                        "criteria": criteria,
                        "passed": sum(criteria.values()),
                        "total": len(criteria),
                        "reviewer_notes": entry.get("notes", ""),
                    }
                )

            SCORES_DIR.mkdir(parents=True, exist_ok=True)
            out_path = SCORES_DIR / f"{session_id}.json"
            out_payload = {
                "schema_version": "1.0.0",
                "session_id": session_id,
                "reviewer": reviewer,
                "graded_utc": utc_now(),
                "protocol": "salted-blind-binary-v1",
                "records": records,
            }
            out_path.write_text(json.dumps(out_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            self._send(
                200,
                "application/json",
                json.dumps({"ok": True, "saved_to": str(out_path.relative_to(ROOT)), "count": len(records)}).encode(),
            )

        def log_message(self, fmt: str, *args: Any) -> None:
            return

    return BlindHandler


def main() -> int:
    parser = argparse.ArgumentParser(description="TapTap Benchmark salted blind-grading server.")
    parser.add_argument("--reviewer", default="MMPB Studio", help="Reviewer name recorded in score sheet.")
    parser.add_argument("--port", type=int, default=8787, help="Local port (default: 8787).")
    parser.add_argument("--seed", type=int, default=None, help="Optional shuffle seed.")
    args = parser.parse_args()

    manifest = build_blind_session(reviewer=args.reviewer, seed=args.seed)
    count = len(manifest["items"])
    if count == 0:
        print("No runs found in runs/<benchmark>/<model>/. Run harness/run_bench.py first.")
        return 1

    print(f"Prepared blind session {manifest['session_id']} with {count} anonymized images.")
    print(f"Open http://127.0.0.1:{args.port} to grade blind. Ctrl+C to stop.")
    with socketserver.TCPServer(("127.0.0.1", args.port), make_handler(manifest["session_id"], args.reviewer)) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped blind grading server.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
