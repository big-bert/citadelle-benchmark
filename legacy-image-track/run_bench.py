#!/usr/bin/env python3
"""
TapTap Benchmark Evaluation Harness — Zero-Shot Image Generation Runner & Importer.

Inspired by Hugging Face's `oneshot-3d-bench` open artifact architecture:
every run produces an immutable folder with raw image, metadata, and trace JSON:
  runs/<benchmark_id>/<model_id>/
    ├── run_1.png
    ├── meta.json
    └── trace.json

Zero external Python dependencies required (standard library urllib/json/hashlib).
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SPEC_BENCHMARKS = ROOT / "spec" / "benchmarks.json"
SPEC_MODELS = ROOT / "spec" / "models.json"
RUNS_DIR = ROOT / "runs"


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def http_json(url: str, headers: dict[str, str], payload: dict[str, Any], timeout: int = 180) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from {url}: {body[:600]}") from exc


def http_bytes(url: str, timeout: int = 120) -> bytes:
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return resp.read()


def call_openai(model_cfg: dict[str, Any], prompt: str) -> tuple[bytes, dict[str, Any]]:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set.")
    base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    payload = {
        "model": model_cfg["api_model"],
        "prompt": prompt,
        "size": "1536x1024",
        "n": 1,
    }
    resp = http_json(f"{base_url}/images/generations", {"Authorization": f"Bearer {api_key}"}, payload)
    item = resp["data"][0]
    if "b64_json" in item:
        img = base64.b64decode(item["b64_json"])
    elif "url" in item:
        img = http_bytes(item["url"])
    else:
        raise RuntimeError("Unexpected OpenAI response format (missing b64_json/url).")
    trace = {"endpoint": f"{base_url}/images/generations", "request": payload, "revised_prompt": item.get("revised_prompt")}
    return img, trace


def call_gemini_imagen(model_cfg: dict[str, Any], prompt: str) -> tuple[bytes, dict[str, Any]]:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set.")
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model_cfg['api_model']}:predict?key={api_key}"
    )
    payload = {
        "instances": [{"prompt": prompt}],
        "parameters": {"sampleCount": 1, "aspectRatio": "4:3"},
    }
    resp = http_json(url, {}, payload)
    b64 = resp["predictions"][0]["bytesBase64Encoded"]
    trace = {"endpoint": "generativelanguage.googleapis.com/v1beta/:predict", "request": payload}
    return base64.b64decode(b64), trace


def call_gemini_native(model_cfg: dict[str, Any], prompt: str) -> tuple[bytes, dict[str, Any]]:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set.")
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model_cfg['api_model']}:generateContent?key={api_key}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseModalities": ["IMAGE"]},
    }
    resp = http_json(url, {}, payload)
    parts = resp["candidates"][0]["content"]["parts"]
    for part in parts:
        inline = part.get("inlineData") or part.get("inline_data")
        if inline and inline.get("data"):
            trace = {"endpoint": "generativelanguage.googleapis.com/v1beta/:generateContent", "request": payload}
            return base64.b64decode(inline["data"]), trace
    raise RuntimeError("Gemini native response did not contain inline image data.")


def call_bfl(model_cfg: dict[str, Any], prompt: str) -> tuple[bytes, dict[str, Any]]:
    api_key = os.environ.get("BFL_API_KEY")
    if not api_key:
        raise RuntimeError("BFL_API_KEY is not set.")
    endpoint = f"https://api.bfl.ai/v1/{model_cfg['api_model']}"
    payload = {"prompt": prompt, "width": 1280, "height": 960, "output_format": "png"}
    job = http_json(endpoint, {"x-key": api_key}, payload)
    polling_url = job.get("polling_url")
    if not polling_url:
        raise RuntimeError(f"BFL response missing polling_url: {job}")
    for _ in range(90):
        time.sleep(1.5)
        req = urllib.request.Request(polling_url, headers={"x-key": api_key})
        with urllib.request.urlopen(req, timeout=60) as resp:
            status = json.loads(resp.read().decode("utf-8"))
        if status.get("status") == "Ready":
            sample_url = status["result"]["sample"]
            return http_bytes(sample_url), {"endpoint": endpoint, "request": payload, "job_id": job.get("id")}
        if status.get("status") in {"Error", "Failed", "Request Moderated"}:
            raise RuntimeError(f"BFL generation failed: {status}")
    raise TimeoutError("Timed out polling BFL image job.")


def call_openai_compat(model_cfg: dict[str, Any], prompt: str) -> tuple[bytes, dict[str, Any]]:
    api_key = os.environ.get("XAI_API_KEY") or os.environ.get("COMPAT_API_KEY")
    base_url = os.environ.get("XAI_BASE_URL", "https://api.x.ai/v1").rstrip("/")
    if not api_key:
        raise RuntimeError("XAI_API_KEY (or COMPAT_API_KEY) is not set.")
    payload = {"model": model_cfg["api_model"], "prompt": prompt, "n": 1, "response_format": "b64_json"}
    resp = http_json(f"{base_url}/images/generations", {"Authorization": f"Bearer {api_key}"}, payload)
    item = resp["data"][0]
    img = base64.b64decode(item["b64_json"]) if "b64_json" in item else http_bytes(item["url"])
    return img, {"endpoint": f"{base_url}/images/generations", "request": payload}


ADAPTERS = {
    "openai": call_openai,
    "gemini": call_gemini_imagen,
    "gemini_native": call_gemini_native,
    "bfl": call_bfl,
    "openai_compat": call_openai_compat,
}


def write_run_artifacts(
    bench: dict[str, Any],
    model: dict[str, Any],
    run_idx: int,
    image_bytes: bytes | None,
    source_image_path: Path | None,
    latency_s: float | None,
    trace_payload: dict[str, Any],
    source_mode: str,
    notes: str = "",
) -> Path:
    out_dir = RUNS_DIR / bench["id"] / model["id"]
    out_dir.mkdir(parents=True, exist_ok=True)
    ext = source_image_path.suffix.lower() if source_image_path else ".png"
    if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
        ext = ".png"
    img_path = out_dir / f"run_{run_idx}{ext}"
    if image_bytes is not None:
        img_path.write_bytes(image_bytes)
    elif source_image_path is not None:
        shutil.copy2(source_image_path, img_path)
    else:
        raise ValueError("Either image_bytes or source_image_path must be supplied.")

    prompt_hash = hashlib.sha256(bench["prompt"].encode("utf-8")).hexdigest()[:16]
    meta = {
        "schema_version": "1.0.0",
        "benchmark_id": bench["id"],
        "model_id": model["id"],
        "api_model": model["api_model"],
        "provider": model["provider"],
        "run_index": run_idx,
        "protocol": "zero-shot-single-turn",
        "source_mode": source_mode,
        "image_file": img_path.name,
        "image_sha256": sha256_file(img_path),
        "prompt_sha256": prompt_hash,
        "latency_seconds": round(latency_s, 3) if latency_s is not None else None,
        "est_cost_usd": model.get("est_cost_usd"),
        "timestamp_utc": utc_now(),
        "notes": notes,
    }
    trace = {
        "benchmark_id": bench["id"],
        "model_id": model["id"],
        "prompt": bench["prompt"],
        "timestamp_utc": meta["timestamp_utc"],
        "source_mode": source_mode,
        "execution": trace_payload,
    }
    save_json(out_dir / f"meta_{run_idx}.json", meta)
    save_json(out_dir / f"trace_{run_idx}.json", trace)
    return out_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="TapTap Benchmark benchmark evaluation harness.")
    parser.add_argument("--benchmarks", help="Comma-separated benchmark IDs (default: all).")
    parser.add_argument("--models", help="Comma-separated model IDs (default: all API-capable).")
    parser.add_argument("--runs", type=int, default=1, help="Zero-shot runs per benchmark/model (default: 1).")
    parser.add_argument("--dry-run", action="store_true", help="Print plan without making API calls.")
    parser.add_argument("--print-prompts", action="store_true", help="Print locked prompts for manual testing.")
    parser.add_argument("--import", dest="do_import", action="store_true", help="Import a manually generated image.")
    parser.add_argument("--benchmark", help="Single benchmark ID (for --import).")
    parser.add_argument("--model", help="Single model ID (for --import).")
    parser.add_argument("--image", help="Path to generated image (for --import).")
    parser.add_argument("--run-index", type=int, default=1, help="Run index for --import (default: 1).")
    parser.add_argument("--notes", default="", help="Optional provenance note for --import.")
    args = parser.parse_args()

    bench_spec = load_json(SPEC_BENCHMARKS)
    model_spec = load_json(SPEC_MODELS)
    benches = {b["id"]: b for b in bench_spec["benchmarks"]}
    models = {m["id"]: m for m in model_spec["models"]}

    if args.print_prompts:
        for b in bench_spec["benchmarks"]:
            print(f"\n=== [{b['id']}] {b['name']} ({b['city']}, {b['country']}) ===")
            print(b["prompt"])
        return 0

    if args.do_import:
        if not (args.benchmark and args.model and args.image):
            parser.error("--import requires --benchmark, --model, and --image.")
        if args.benchmark not in benches:
            parser.error(f"Unknown benchmark '{args.benchmark}'. Choices: {', '.join(benches)}")
        if args.model not in models:
            parser.error(f"Unknown model '{args.model}'. Add it to spec/models.json first.")
        src = Path(args.image).expanduser().resolve()
        if not src.is_file():
            parser.error(f"Image file not found: {src}")
        out_dir = write_run_artifacts(
            bench=benches[args.benchmark],
            model=models[args.model],
            run_idx=args.run_index,
            image_bytes=None,
            source_image_path=src,
            latency_s=None,
            trace_payload={"imported_from": src.name},
            source_mode="manual-import",
            notes=args.notes,
        )
        print(f"Imported run into {out_dir}")
        return 0

    selected_benches = [b.strip() for b in args.benchmarks.split(",")] if args.benchmarks else list(benches.keys())
    selected_models = [m.strip() for m in args.models.split(",")] if args.models else list(models.keys())

    for b_id in selected_benches:
        if b_id not in benches:
            parser.error(f"Unknown benchmark: {b_id}")
    for m_id in selected_models:
        if m_id not in models:
            parser.error(f"Unknown model: {m_id}")

    total_cost = 0.0
    for m_id in selected_models:
        model = models[m_id]
        adapter = model["adapter"]
        for b_id in selected_benches:
            bench = benches[b_id]
            for run_idx in range(1, args.runs + 1):
                total_cost += float(model.get("est_cost_usd") or 0.0)
                if args.dry_run:
                    print(f"[DRY-RUN] {m_id:24s} × {b_id:10s} (run {run_idx}) adapter={adapter}")
                    continue
                if adapter == "manual":
                    print(f"[SKIP] {m_id} uses manual adapter — import via --import.")
                    continue
                fn = ADAPTERS.get(adapter)
                if not fn:
                    print(f"[ERR] Unsupported adapter '{adapter}' for {m_id}", file=sys.stderr)
                    continue
                print(f"[RUN] {m_id} × {b_id} (run {run_idx})...", flush=True)
                t0 = time.perf_counter()
                try:
                    img_bytes, trace = fn(model, bench["prompt"])
                    dt = time.perf_counter() - t0
                    out_dir = write_run_artifacts(
                        bench=bench,
                        model=model,
                        run_idx=run_idx,
                        image_bytes=img_bytes,
                        source_image_path=None,
                        latency_s=dt,
                        trace_payload=trace,
                        source_mode=f"api:{adapter}",
                    )
                    print(f"      saved -> {out_dir} ({dt:.2f}s)")
                except Exception as exc:  # noqa: BLE001
                    print(f"      FAILED: {exc}", file=sys.stderr)

    if args.dry_run:
        print(f"\nEstimated API cost: ~${total_cost:.2f} USD")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
