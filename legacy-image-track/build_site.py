#!/usr/bin/env python3
"""
TapTap Benchmark Static Site & Hugging Face Dataset Compiler.

Reads:
  - spec/benchmarks.json
  - spec/models.json
  - runs/<benchmark>/<model>/meta_*.json
  - scores/*.json

Produces:
  - web/data/benchmark-data.json  (consumed directly by the static web UI)
  - web/runs/...                  (copies run images for static web serving)
  - export/hf-dataset/metadata.jsonl (Hugging Face Datasets compatible manifest)

If no real runs exist yet, `--allow-sample` (enabled by default when runs/ is empty)
generates a clearly flagged `is_sample_data: true` preview dataset so the full
scientific interface can be inspected and styled immediately before API execution.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SPEC_BENCHMARKS = ROOT / "spec" / "benchmarks.json"
SPEC_MODELS = ROOT / "spec" / "models.json"
RUNS_DIR = ROOT / "runs"
SCORES_DIR = ROOT / "scores"
WEB_DATA = ROOT / "web" / "data" / "benchmark-data.json"
WEB_RUNS = ROOT / "web" / "runs"
HF_EXPORT = ROOT / "export" / "hf-dataset"


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def compute_model_summary(
    model: dict[str, Any],
    benches: list[dict[str, Any]],
    runs_by_bench: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    bench_scores: dict[str, float | None] = {}
    dim_hits: dict[str, list[int]] = defaultdict(list)
    latencies: list[float] = []
    costs: list[float] = []

    for bench in benches:
        b_id = bench["id"]
        run = runs_by_bench.get(b_id)
        if not run:
            bench_scores[b_id] = None
            continue
        criteria = run.get("criteria") or {}
        if criteria:
            passed = sum(1 for v in criteria.values() if v)
            total = len(bench["rubric"])
            bench_scores[b_id] = round((passed / total) * 100.0, 1)
            for item in bench["rubric"]:
                if item["id"] in criteria:
                    dim_hits[item["dimension"]].append(1 if criteria[item["id"]] else 0)
        else:
            bench_scores[b_id] = None

        if run.get("latency_seconds") is not None:
            latencies.append(float(run["latency_seconds"]))
        if run.get("est_cost_usd") is not None:
            costs.append(float(run["est_cost_usd"]))

    scored_vals = [v for v in bench_scores.values() if v is not None]
    overall = round(sum(scored_vals) / len(scored_vals), 1) if scored_vals else None

    lt_vals = [bench_scores[b["id"]] for b in benches if b["group"] == "long_tail" and bench_scores[b["id"]] is not None]
    ctrl_vals = [bench_scores[b["id"]] for b in benches if b["group"] == "control" and bench_scores[b["id"]] is not None]

    long_tail_avg = round(sum(lt_vals) / len(lt_vals), 1) if lt_vals else None
    control_avg = round(sum(ctrl_vals) / len(ctrl_vals), 1) if ctrl_vals else None
    representation_gap = (
        round(control_avg - long_tail_avg, 1)
        if (control_avg is not None and long_tail_avg is not None)
        else None
    )

    dimensions = {
        dim: round((sum(vals) / len(vals)) * 100.0, 1)
        for dim, vals in sorted(dim_hits.items())
        if vals
    }

    return {
        **model,
        "overall_score": overall,
        "control_score": control_avg,
        "long_tail_score": long_tail_avg,
        "representation_gap": representation_gap,
        "benchmark_scores": bench_scores,
        "dimensions": dimensions,
        "avg_latency_s": round(sum(latencies) / len(latencies), 2) if latencies else None,
        "total_cost_usd": round(sum(costs), 3) if costs else None,
        "runs": runs_by_bench,
    }


def build_sample_payload(bench_spec: dict[str, Any], model_spec: dict[str, Any]) -> dict[str, Any]:
    """
    Deterministic PRE-RUN preview dataset clearly tagged `is_sample_data: true`.
    Replaced automatically as soon as real runs exist in runs/ and scores/.
    """
    sample_profiles: dict[str, dict[str, list[int]]] = {
        "gpt-image-1": {
            "taptap":    [1, 1, 1, 1, 1, 0, 1, 1, 1, 1],
            "carrapide": [0, 1, 1, 1, 0, 1, 0, 1, 1, 1],
            "vespa":     [1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
            "tgv":       [1, 1, 1, 0, 1, 1, 1, 1, 1, 1],
        },
        "imagen-4": {
            "taptap":    [1, 1, 1, 0, 1, 0, 1, 1, 1, 1],
            "carrapide": [1, 1, 1, 1, 0, 1, 1, 1, 1, 1],
            "vespa":     [1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
            "tgv":       [1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
        },
        "gemini-2.5-flash-image": {
            "taptap":    [1, 0, 1, 0, 1, 0, 1, 1, 1, 1],
            "carrapide": [0, 1, 0, 1, 0, 1, 0, 1, 1, 1],
            "vespa":     [1, 1, 1, 1, 0, 1, 1, 1, 1, 1],
            "tgv":       [1, 1, 1, 0, 1, 1, 1, 1, 1, 1],
        },
        "flux-2-pro": {
            "taptap":    [1, 1, 1, 1, 0, 0, 1, 1, 1, 1],
            "carrapide": [1, 1, 1, 0, 0, 1, 1, 1, 1, 1],
            "vespa":     [1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
            "tgv":       [1, 1, 1, 1, 1, 0, 1, 1, 1, 1],
        },
        "qwen-image": {
            "taptap":    [0, 1, 1, 0, 1, 0, 0, 1, 1, 1],
            "carrapide": [0, 1, 0, 0, 0, 1, 0, 1, 1, 1],
            "vespa":     [1, 1, 1, 1, 0, 1, 1, 1, 1, 1],
            "tgv":       [1, 0, 1, 0, 1, 1, 1, 1, 1, 1],
        },
        "grok-2-image": {
            "taptap":    [0, 0, 1, 0, 1, 0, 0, 1, 1, 1],
            "carrapide": [0, 1, 0, 0, 0, 0, 0, 1, 1, 1],
            "vespa":     [1, 1, 1, 1, 1, 0, 1, 1, 1, 1],
            "tgv":       [1, 1, 1, 0, 1, 0, 1, 1, 1, 1],
        },
    }
    sample_latencies = {
        "gpt-image-1": 14.2,
        "imagen-4": 9.6,
        "gemini-2.5-flash-image": 6.4,
        "flux-2-pro": 8.1,
        "qwen-image": 11.3,
        "grok-2-image": 7.8,
    }
    sample_notes = {
        "taptap": "Schema preview: typical failure modes are Kreyòl brow spelling and school-bus substitution.",
        "carrapide": "Schema preview: models frequently substitute modern vans for the vintage Renault Saviem SG2 cab.",
        "vespa": "Schema preview: high control accuracy; common misses are single-sided front fork and badge kerning.",
        "tgv": "Schema preview: pantograph-to-catenary wire continuity is the primary engineering stress point.",
    }

    benches = bench_spec["benchmarks"]
    compiled_models = []
    for model in model_spec["models"]:
        m_id = model["id"]
        runs_by_bench: dict[str, Any] = {}
        for bench in benches:
            b_id = bench["id"]
            bits = sample_profiles.get(m_id, {}).get(b_id, [1, 0, 1, 0, 1, 0, 1, 1, 1, 1])
            criteria = {item["id"]: bits[i] for i, item in enumerate(bench["rubric"])}
            blind_hash = hashlib.sha256(f"sample:{m_id}:{b_id}".encode()).hexdigest()[:10]
            runs_by_bench[b_id] = {
                "run_index": 1,
                "image_url": None,
                "blind_id": blind_hash,
                "source_mode": "sample-schema",
                "latency_seconds": sample_latencies.get(m_id, 9.0),
                "est_cost_usd": model.get("est_cost_usd"),
                "timestamp_utc": "2026-12-10T00:00:00+00:00",
                "criteria": criteria,
                "passed": sum(bits),
                "total": len(bits),
                "reviewer_notes": sample_notes[b_id],
            }
        compiled_models.append(compute_model_summary(model, benches, runs_by_bench))

    compiled_models.sort(key=lambda m: (m["overall_score"] or -1), reverse=True)
    return {
        "schema_version": bench_spec["schema_version"],
        "is_sample_data": True,
        "generated_utc": utc_now(),
        "benchmark_name": bench_spec["benchmark_name"],
        "protocol": bench_spec["protocol"],
        "lineage": bench_spec["lineage"],
        "groups": bench_spec["groups"],
        "benchmarks": benches,
        "models": compiled_models,
        "reviewers": ["Pre-run schema preview (awaiting first live blind session)"],
    }


def build_live_payload(bench_spec: dict[str, Any], model_spec: dict[str, Any]) -> dict[str, Any] | None:
    meta_files = sorted(RUNS_DIR.glob("*/*/meta_*.json")) if RUNS_DIR.exists() else []
    if not meta_files:
        return None

    # Aggregate blind score sheets (latest reviewer sheet per benchmark/model/run_index)
    score_lookup: dict[tuple[str, str, int], dict[str, Any]] = {}
    reviewers: set[str] = set()
    if SCORES_DIR.exists():
        for sp in sorted(SCORES_DIR.glob("*.json")):
            sheet = load_json(sp)
            if sheet.get("reviewer"):
                reviewers.add(sheet["reviewer"])
            for rec in sheet.get("records", []):
                key = (rec["benchmark_id"], rec["model_id"], int(rec.get("run_index", 1)))
                score_lookup[key] = rec

    benches = bench_spec["benchmarks"]
    models_map = {m["id"]: m for m in model_spec["models"]}
    runs_per_model: dict[str, dict[str, Any]] = defaultdict(dict)
    hf_rows: list[dict[str, Any]] = []

    if WEB_RUNS.exists():
        shutil.rmtree(WEB_RUNS)

    for mf in meta_files:
        meta = load_json(mf)
        b_id = meta["benchmark_id"]
        m_id = meta["model_id"]
        run_idx = int(meta.get("run_index", 1))
        if m_id not in models_map:
            continue

        img_src = mf.parent / meta["image_file"]
        rel_img = f"runs/{b_id}/{m_id}/{meta['image_file']}"
        if img_src.is_file():
            dst = ROOT / "web" / rel_img
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(img_src, dst)

        rec = score_lookup.get((b_id, m_id, run_idx), {})
        criteria = rec.get("criteria") or {}
        run_obj = {
            "run_index": run_idx,
            "image_url": rel_img if img_src.is_file() else None,
            "blind_id": rec.get("blind_id") or meta.get("image_sha256", "")[:10],
            "source_mode": meta.get("source_mode"),
            "latency_seconds": meta.get("latency_seconds"),
            "est_cost_usd": meta.get("est_cost_usd"),
            "timestamp_utc": meta.get("timestamp_utc"),
            "criteria": criteria,
            "passed": sum(1 for v in criteria.values() if v) if criteria else None,
            "total": len(criteria) if criteria else 10,
            "reviewer_notes": rec.get("reviewer_notes") or meta.get("notes") or "",
        }
        # Use run_1 as primary display record for v1
        if b_id not in runs_per_model[m_id] or run_idx == 1:
            runs_per_model[m_id][b_id] = run_obj

        hf_rows.append(
            {
                "file_name": rel_img,
                "benchmark_id": b_id,
                "model_id": m_id,
                "api_model": meta.get("api_model"),
                "provider": meta.get("provider"),
                "run_index": run_idx,
                "passed": run_obj["passed"],
                "total": run_obj["total"],
                "criteria_json": json.dumps(criteria, sort_keys=True),
                "latency_seconds": meta.get("latency_seconds"),
                "est_cost_usd": meta.get("est_cost_usd"),
                "timestamp_utc": meta.get("timestamp_utc"),
            }
        )

    compiled_models = [
        compute_model_summary(models_map[m_id], benches, runs_per_model[m_id])
        for m_id in runs_per_model
    ]
    compiled_models.sort(key=lambda m: (m["overall_score"] if m["overall_score"] is not None else -1), reverse=True)

    # Export Hugging Face Datasets compatible metadata.jsonl
    HF_EXPORT.mkdir(parents=True, exist_ok=True)
    with (HF_EXPORT / "metadata.jsonl").open("w", encoding="utf-8") as f:
        for row in hf_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    return {
        "schema_version": bench_spec["schema_version"],
        "is_sample_data": False,
        "generated_utc": utc_now(),
        "benchmark_name": bench_spec["benchmark_name"],
        "protocol": bench_spec["protocol"],
        "lineage": bench_spec["lineage"],
        "groups": bench_spec["groups"],
        "benchmarks": benches,
        "models": compiled_models,
        "reviewers": sorted(reviewers) if reviewers else ["Ungraded runs present — run harness/blind_grader.py"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile TapTap Benchmark static benchmark data & HF export.")
    parser.add_argument("--force-sample", action="store_true", help="Write sample preview dataset.")
    args = parser.parse_args()

    bench_spec = load_json(SPEC_BENCHMARKS)
    model_spec = load_json(SPEC_MODELS)

    payload = None if args.force_sample else build_live_payload(bench_spec, model_spec)
    if payload is None:
        payload = build_sample_payload(bench_spec, model_spec)
        mode = "SAMPLE PREVIEW"
    else:
        mode = "LIVE RUNS"

    save_json(WEB_DATA, payload)
    print(f"[{mode}] Built {WEB_DATA.relative_to(ROOT)} ({len(payload['models'])} models, {len(payload['benchmarks'])} benchmarks)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
