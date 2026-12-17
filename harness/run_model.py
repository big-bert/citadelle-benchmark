#!/usr/bin/env python3
"""
Citadelle Benchmark runner: one model, one prompt, one shot.

Follows the process of Hugging Face's One-Shot 3D Bench (the Boeing 747 benchmark,
https://huggingface.co/datasets/cfahlgren1/oneshot-3d-bench): each model gets the
prompt, an empty folder and headless Blender, inside the same agent tool they used
(Claude Code for Claude, Codex for GPT, Pi for everything else).

  python3 harness/run_model.py --list                          what has run, what has not
  python3 harness/run_model.py citadelle haiku-5-5 --dry-run   show the command, run nothing
  python3 harness/run_model.py citadelle haiku-5-5 --launch    start the paid GPU job and agent

Subjects are listed in spec/models.json (citadelle, tap-tap), each with its own prompt.

The agent works in an empty folder OUTSIDE this repository (~/taptap-work by default,
or $TAPTAP_WORKDIR) so it sees nothing of the project. When it stops, the folder is
copied as it is to runs/<subject>/<model>/, the session to traces/, and the figures
(time, cost, tokens) to runs/<subject>/<model>/meta.json.

A model that already has a meta.json is refused: one shot means one shot. A rerun
needs --redo "<reason>", and the reason is published with the run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

if __package__:
    from . import hf_blender
else:
    import hf_blender

ROOT = Path(__file__).resolve().parent.parent
SPEC = json.loads((ROOT / "spec" / "models.json").read_text(encoding="utf-8"))
SUBJECTS = {s["id"]: s for s in SPEC["subjects"]}
EFFORT = SPEC["reasoning_effort"]
LIMIT_S = SPEC["time_limit_minutes"] * 60
WORK_ROOT = Path(os.environ.get("TAPTAP_WORKDIR", Path.home() / "taptap-work"))

# Set by use_subject() before anything runs.
SUBJECT = PROMPT = RUNS = TRACES = WORK = None


def use_subject(subject_id: str) -> None:
    global SUBJECT, PROMPT, RUNS, TRACES, WORK
    SUBJECT = subject_id
    PROMPT = (ROOT / SUBJECTS[subject_id]["prompt_file"]).read_text(encoding="utf-8").strip()
    RUNS = ROOT / "runs" / subject_id
    TRACES = ROOT / "traces" / subject_id
    WORK = WORK_ROOT / subject_id


def version_of(cmd: list[str]) -> str:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.strip()
        return out.splitlines()[0] if out else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def command_for(model: dict, workdir: Path, session_dir: Path) -> tuple[list[str], bool]:
    """Returns (argv, prompt_on_stdin)."""
    h = model["harness"]
    if h == "claude-code":
        return [
            "claude", "-p",
            "--model", model["model_id"],
            "--effort", EFFORT,
            "--output-format", "stream-json", "--verbose",
            "--permission-mode", "acceptEdits",
            "--allowedTools", "Bash", "Read", "Write", "Edit", "Glob", "Grep",
            "--disable-slash-commands",
        ], True
    if h == "codex":
        return [
            "codex", "exec",
            "-m", model["model_id"],
            "-c", f'model_reasoning_effort="{EFFORT}"',
            "-s", "workspace-write",
            "-c", "sandbox_workspace_write.network_access=true",
            "--skip-git-repo-check", "--json",
            "-C", str(workdir), "-",
        ], True
    if h == "pi":
        return [
            "pi", "-p",
            "--provider", model.get("provider", "huggingface"),
            "--model", model["model_id"],
            "--thinking", EFFORT,
            "--mode", "json",
            "--no-context-files", "--no-skills", "--no-extensions", "--no-prompt-templates",
            "--session-dir", str(session_dir),
            PROMPT,
        ], False
    sys.exit(f"Unknown harness: {h}")


def read_events(path: Path) -> list[dict]:
    events = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if isinstance(obj, dict):
            events.append(obj)
    return events


def figures(model: dict, events: list[dict]) -> dict:
    """Cost and tokens, measured the way the reference measured them."""
    h = model["harness"]
    out = {"cost_usd": None, "cost_basis": "", "input_tokens": None,
           "cached_input_tokens": None, "output_tokens": None, "session_id": None}

    if h == "claude-code":
        for e in events:
            out["session_id"] = e.get("session_id") or out["session_id"]
            if e.get("type") == "result":
                out["cost_usd"] = e.get("total_cost_usd")
                u = e.get("usage") or {}
                out["input_tokens"] = u.get("input_tokens")
                out["cached_input_tokens"] = u.get("cache_read_input_tokens")
                out["output_tokens"] = u.get("output_tokens")
        out["cost_basis"] = "Claude Code's own session cost estimate at API list prices"

    elif h == "codex":
        tot = {"input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0}
        for e in events:
            out["session_id"] = e.get("thread_id") or out["session_id"]
            u = e.get("usage") if e.get("type") == "turn.completed" else None
            for k in tot:
                tot[k] += int((u or {}).get(k) or 0)
        out.update(tot)
        p = model.get("usd_per_million")  # {"input": .., "cached_input": .., "output": ..}
        if p:
            fresh = tot["input_tokens"] - tot["cached_input_tokens"]
            out["cost_usd"] = round((fresh * p["input"] + tot["cached_input_tokens"] * p["cached_input"]
                                     + tot["output_tokens"] * p["output"]) / 1e6, 2)
            out["cost_basis"] = "Tokens from the Codex session x OpenAI API list prices"
        else:
            out["cost_basis"] = "Not priced: add usd_per_million for this model in spec/models.json"

    elif h == "pi":
        cost, tin, tout, tcache, seen = 0.0, 0, 0, 0, False
        for e in events:
            msg = e.get("message") if isinstance(e.get("message"), dict) else {}
            if e.get("type") != "message_end" or msg.get("role") != "assistant":
                continue
            u = msg.get("usage") or {}
            c = u.get("cost")
            cost += float(c.get("total", 0) if isinstance(c, dict) else (c or 0))
            tin += int(u.get("input") or 0)
            tout += int(u.get("output") or 0)
            tcache += int(u.get("cacheRead") or 0)
            seen = True
        if seen:
            out.update(cost_usd=round(cost, 2), input_tokens=tin, cached_input_tokens=tcache, output_tokens=tout)
        out["cost_basis"] = "Cost reported by Pi for its provider"
    return out


def save_trace(model: dict, fig: dict, stdout_file: Path, session_dir: Path, workdir: Path) -> str | None:
    dest = TRACES / model["harness"] / f"{model['slug']}.jsonl"
    dest.parent.mkdir(parents=True, exist_ok=True)
    src = None
    if model["harness"] == "claude-code" and fig["session_id"]:
        hits = list((Path.home() / ".claude" / "projects").glob(f"*/{fig['session_id']}.jsonl"))
        src = hits[0] if hits else None
    elif model["harness"] == "pi":
        hits = sorted(session_dir.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime)
        src = hits[-1] if hits else None
    shutil.copyfile(src or stdout_file, dest)
    return str(dest.relative_to(ROOT))


def list_models() -> None:
    for sid, subject in SUBJECTS.items():
        print(f"\n{subject['name']}  ({sid})")
        print(f"  {'model':22} {'harness':12} status")
        for m in SPEC["models"]:
            meta = ROOT / "runs" / sid / m["slug"] / "meta.json"
            status = "not run"
            if meta.exists():
                d = json.loads(meta.read_text())
                cost = "?" if d.get("cost_usd") is None else f"${d['cost_usd']:.2f}"
                state = d.get("status", "done")
                status = f"{state}  {d.get('minutes', '?')} min  {cost}" + ("  (stopped at the limit)" if d.get("timed_out") else "")
            print(f"  {m['slug']:22} {m['harness']:12} {status}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Run one model on one subject, one shot.")
    ap.add_argument("subject", nargs="?", help=f"one of: {', '.join(SUBJECTS)}")
    ap.add_argument("model", nargs="?", help="model slug from spec/models.json")
    ap.add_argument("--list", action="store_true")
    action = ap.add_mutually_exclusive_group()
    action.add_argument("--dry-run", action="store_true", help="preview only (default)")
    action.add_argument("--launch", action="store_true", help="start a billable Hugging Face GPU sandbox")
    ap.add_argument("--smoke", action="store_true", help="only run the remote CUDA render check")
    ap.add_argument("--flavor", choices=hf_blender.FLAVORS, default="l4x1")
    ap.add_argument("--redo", metavar="REASON", help="rerun a model that already ran; the reason is published")
    args = ap.parse_args()

    gpu_plan = f"Hugging Face Jobs / {args.flavor} / Blender 5.3.0 / CUDA"
    if args.smoke:
        if args.list or args.model or args.subject or args.redo:
            ap.error("--smoke takes no model, subject, --list or --redo")
        print(gpu_plan)
        if args.launch:
            hf_blender.smoke_test(args.flavor)
        else:
            print("Preview only. Add --launch for a billable GPU check.")
        return
    if args.list or not args.subject:
        return list_models()
    if args.subject not in SUBJECTS or not args.model:
        sys.exit(f"Usage: run_model.py <subject> <model>. Subjects: {', '.join(SUBJECTS)}. Try --list.")
    use_subject(args.subject)

    model = next((m for m in SPEC["models"] if m["slug"] == args.model), None)
    if not model:
        sys.exit(f"No model '{args.model}' in spec/models.json. Try --list.")

    out_dir = RUNS / model["slug"]
    workdir = WORK / model["slug"]
    session_dir = WORK / f"{model['slug']}.sessions"
    stdout_file = WORK / f"{model['slug']}.stdout.jsonl"
    argv, on_stdin = command_for(model, workdir, session_dir)

    print(gpu_plan)
    if not args.launch:
        print("Preview only. Add --launch to start a billable GPU job.")
        print(f"Folder : {workdir}\nLimit  : {LIMIT_S // 60} min\nCommand: {' '.join(a if a != PROMPT else '<prompt>' for a in argv)}"
              f"{'  < prompt' if on_stdin else ''}")
        return

    if (out_dir / "meta.json").exists() and not args.redo:
        sys.exit(f"{model['slug']} already ran on {SUBJECT}. One shot means one shot; use --redo \"reason\" if the run was invalid.")
    if not shutil.which(argv[0]):
        sys.exit(f"'{argv[0]}' is not installed.")
    if model["harness"] == "pi":
        catalog = subprocess.run(["pi", "--offline", "--no-extensions", "--list-models", model["provider"]],
                                 text=True, capture_output=True, timeout=30, check=True)
        if not any(row.split()[:2] == [model["provider"], model["model_id"]] for row in catalog.stdout.splitlines()):
            sys.exit(f"Pi does not list {model['model_id']}. Check provider access before booking a GPU.")
    if workdir.exists() and any(workdir.iterdir()) and not args.redo:
        sys.exit(f"{workdir} is not empty. Empty it or use --redo.")

    with hf_blender.gpu_session(args.flavor, workdir) as (compute, bin_dir):
        if args.redo and workdir.exists():
            shutil.rmtree(workdir)
        workdir.mkdir(parents=True, exist_ok=True)
        session_dir.mkdir(parents=True, exist_ok=True)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDECODE", "CLAUDE_CODE"))}
        env["PATH"] = bin_dir + os.pathsep + os.environ["PATH"]
        print(f"Running {model['name']} on {SUBJECT} in {workdir} (limit {LIMIT_S // 60} min)…", flush=True)
        started = datetime.now(timezone.utc).replace(microsecond=0)
        t0 = time.monotonic()
        timed_out = False
        with stdout_file.open("wb") as so:
            proc = subprocess.Popen(argv, cwd=workdir, env=env, stdout=so, stderr=subprocess.STDOUT,
                                    stdin=subprocess.PIPE if on_stdin else subprocess.DEVNULL,
                                    start_new_session=True)
            try:
                proc.communicate(input=PROMPT.encode() if on_stdin else None, timeout=LIMIT_S)
            except subprocess.TimeoutExpired:
                timed_out = True
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGTERM)
                    try:
                        proc.wait(timeout=20)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid, signal.SIGKILL)
                        proc.wait()
        minutes = round((time.monotonic() - t0) / 60)
        used_blender = (Path(bin_dir) / "invoked").exists()

    events = read_events(stdout_file)
    fig = figures(model, events)
    trace = save_trace(model, fig, stdout_file, session_dir, workdir)

    if (proc.returncode and not timed_out) or not used_blender:
        sys.exit(f"Agent failed or did not use remote Blender (exit {proc.returncode}). "
                 f"Trace saved to {trace}. Inspect {workdir} before retrying with --redo.")

    if out_dir.exists():
        shutil.rmtree(out_dir)
    shutil.copytree(workdir, out_dir, symlinks=True)
    meta = {
        "subject": SUBJECT,
        "slug": model["slug"],
        "model": model["name"],
        "org": model["org"],
        "harness": model["harness"],
        "harness_version": version_of([argv[0], "--version"]),
        "model_id": model["model_id"],
        "reasoning_effort": EFFORT,
        "blender": "Blender " + compute["blender"],
        "compute": compute,
        "prompt_sha256": hashlib.sha256(PROMPT.encode()).hexdigest(),
        "started_utc": started.isoformat(),
        "minutes": minutes,
        "timed_out": timed_out,
        "exit_code": proc.returncode,
        **{k: v for k, v in fig.items() if k != "session_id"},
        "trace": trace,
        "notes": f"Rerun: {args.redo}" if args.redo else "",
    }
    have = [f for f in ("build.py", "scene.glb", "render.png", "index.html")
            if (out_dir / f).is_file() and not (out_dir / f).is_symlink()]
    meta["status"] = "done" if len(have) == 4 else "incomplete"
    (out_dir / "meta.json").unlink(missing_ok=True)
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    print(f"{meta['status'].capitalize()} in {minutes} min{' (stopped at the limit)' if timed_out else ''}. Delivered: {', '.join(have) or 'nothing'}.")
    print(f"Saved to {out_dir.relative_to(ROOT)}. Next: python3 harness/build_site.py")


if __name__ == "__main__":
    main()
