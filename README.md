# Citadelle Benchmark

**One prompt. No follow-ups. Build a piece of Haiti in Blender, ship it as a GLB.**

The first challenge is the **Citadelle Henry**, also known as the **Citadelle Laferrière**. The second is a Haitian **Tap-Tap**.

[Research site](https://haiti.la/citadellebenchmark/) · [Hugging Face dataset](https://huggingface.co/datasets/bigberty/citadelle-benchmark) · [Interactive Space](https://huggingface.co/spaces/bigberty/citadelle-benchmark)

**Research protocol** · 2 prompts · 14 planned models · 45 minutes each · No ranking

Bertrand Martin and [MMPB Studio](https://mmpb.studio/) maintain this project.
The [software](LICENSE) is MIT licensed. The [prompts and data](DATA_LICENSE) are available under CC BY 4.0.

Each model gets one prompt, an empty folder and headless Blender 5.3. It has to write a script that builds the subject from nothing, check its own renders, and hand back a `.glb` and a three.js page. The public site shows the four requested files and run statistics. The original workspace and raw trace stay private.

## Why two names?

Would a model build the same fortress if it saw only the name Citadelle Henry?
The first round gives all agents both names. A reliable comparison of the names
would require a separate experiment. Read [the historical context and study proposal](https://haiti.la/citadellebenchmark/#names).

## Explore without a GPU

With Python 3.10+ and Bash, run the following from the repository root.

```bash
python3 -m unittest discover -v
python3 harness/run_model.py --list
./deploy.sh --stage
python3 -m http.server 8080 --directory dist
```

Open [the local benchmark](http://localhost:8080/citadellebenchmark/).
The protocol release contains the prompts, source and model registry. Empty tiles
indicate pending runs. The configured models depend on provider availability.

## Reference

This project follows Hugging Face's **Boeing 747 benchmark**, [`cfahlgren1/oneshot-3d-bench`](https://huggingface.co/datasets/cfahlgren1/oneshot-3d-bench) (One-Shot 3D Bench, by Caleb Fahlgren, CC-BY-4.0), and its published sessions in [`cfahlgren1/oneshot-3d-bench-traces`](https://huggingface.co/datasets/cfahlgren1/oneshot-3d-bench-traces).

The two benchmarks share the same one-shot format.

| | One-Shot 3D Bench | Citadelle Benchmark |
|---|---|---|
| Subjects | Boeing 747, steam locomotive | Citadelle Henry, Haitian Tap-Tap |
| Prompt | one per subject, published | one per subject, published: [`PROMPT-citadelle.md`](PROMPT-citadelle.md), [`PROMPT-tap-tap.md`](PROMPT-tap-tap.md), same rules and deliverables |
| Tools | Claude Code, Codex, Pi (Hugging Face Inference Providers) | the same three |
| Models | 14 | the same 14 to start ([`spec/models.json`](spec/models.json)) |
| Reasoning effort | high | high |
| Time limit | 45 minutes (second round) | 45 minutes |
| Published per run | `build.py`, `scene.glb`, `render.png`, `index.html`, cost, time, triangles, trace | four deliverables, model cost when available, time, triangles, GPU details |
| Scoring | none: "one sample per model and not a ranking" | none |

The agent CLI runs locally. Each benchmark run gets a dedicated remote Blender machine through [Hugging Face Jobs](https://huggingface.co/docs/huggingface_hub/guides/sandbox).

The Citadelle task emphasizes architecture and terrain. The Tap-Tap task adds paint and lettering that must survive export to GLB. The prompts prohibit downloaded assets but leave web research open. A single run cannot establish what a model knows from memory.

## Run Blender on a Hugging Face GPU

Use a Linux controller with Python 3.10+ and the agent CLI for the selected model. Blender is installed only in the remote sandbox. Your local Hugging Face login needs Jobs access and a positive compute balance. [Pro credits apply to Jobs](https://huggingface.co/docs/hub/jobs-pricing). The GPU is billed during setup and while the agent thinks, generates code and inspects results. Model inference is billed separately.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r harness/requirements.txt
hf auth whoami
# Run hf auth login if needed. Never put a token in the repository.

python harness/run_model.py --list
python harness/run_model.py --smoke                    # preview only
python harness/run_model.py citadelle haiku-5-5        # preview only
```

Only `--launch` allocates a GPU. Start with a standalone CUDA render and a round trip through the agent's Blender command. It uploads a test script and downloads a GLB of Blender's default scene. This uses no model and creates no benchmark entry.

```bash
python harness/run_model.py --smoke --launch
```

The default is one NVIDIA L4 (`l4x1`). Use `--flavor t4-small` or `--flavor a10g-small` to change it. Keep the hardware consistent across runs you intend to compare. Confirm access to the selected model before launching.

| Model family | Local agent | Authentication |
|---|---|---|
| Claude | Claude Code | Claude subscription or `ANTHROPIC_API_KEY` |
| GPT | Codex | ChatGPT subscription or `OPENAI_API_KEY` |
| Open weights | Pi | Hugging Face Inference Providers access through `HF_TOKEN` |

```bash
python harness/run_model.py citadelle haiku-5-5 --launch
python harness/build_site.py
```

### How a run works

1. The runner creates a dedicated GPU sandbox in the signed-in account. It downloads [Blender 5.3.0](https://download.blender.org/release/Blender5.3/) and checks the archive against the official SHA-256 manifest. A 32 × 32 Cycles render must succeed with a CUDA device before the 45-minute timer starts.
2. The CLI works in an empty subdirectory of `~/taptap-work/` or `$TAPTAP_WORKDIR`. Its temporary `blender` command sends changed regular files to the same GPU sandbox on each invocation. Hidden paths and symlinks are skipped. The runner requests CUDA for Cycles. Other engines and procedural modeling may use the remote CPU.
3. The command returns output files for local inspection when Blender exits. Use the standard `blender -b -P build.py` and relative paths. Transfers count toward the time limit. Only files returned before the deadline are available locally.
4. The runner requests shutdown on exit. If the controller disconnects, check [Jobs](https://huggingface.co/jobs) and cancel any leftover job with `hf jobs cancel JOB_ID`. A 50-minute idle timeout provides a fallback.
5. The runner records hardware in `meta.json`. Failed agent exits and runs with no successful remote Blender invocation leave diagnostics outside the public results. Inspect the work folder and trace first. A rerun requires `--redo "reason"` and replaces the previous working files and result. Back up anything you need to keep.

Use a separate local account or isolated controller for untrusted agents. They still execute shell commands locally and need network access and the temporary PATH entry. The GPU sandbox receives no forwarded Hub token or agent login. Keep credentials outside the submission folder and review generated files before publication.

## Publish under haiti.la

```bash
./deploy.sh --stage
python3 -m http.server 8080 --directory dist
# Open http://localhost:8080/citadellebenchmark/
```

The benchmark owns only `/var/www/haitila/citadellebenchmark/`. The haiti.la homepage deploys independently. The deploy script uses the same `DEPLOY_SSH` (default `myserver`) and `DEPLOY_PATH` (default `/var/www/haitila`) settings as the home page and appends the benchmark directory.

1. Include [the haiti.la snippet](deploy/nginx-citadellebenchmark.conf) in the existing HTTPS server before publishing model-authored HTML. It isolates those documents with a sandbox policy, supports cross-origin GLB reads and handles the trailing slash. Check `sudo nginx -t` before reloading Nginx.
2. Run `./deploy.sh` for an rsync preview, then `./deploy.sh --live` to publish after confirmation. Check the page and `/citadellebenchmark/data/benchmark-data.json`.
3. To add the link to the home page menu, run `git -C ../haitila apply "$PWD/deploy/haitila-menu.patch"` from this repository and publish the home page through its own release process.
4. Once the new URL works, replace the old mmpb.studio locations with [the redirect snippet](deploy/nginx-repere.conf). Test the Nginx config and reload. The redirect preserves subpaths and query parameters.

Run the offline checks with `python -m unittest discover -v`.

## Publish the research protocol

The public release includes the runner, GPU setup, tests, site, both prompts and
the archived image track. The Hugging Face dataset has one row per prompt, with
the exact wording and SHA-256 digest. The static Space includes a downloadable
copy of the GitHub source. It uses no GPU and contains no model runs.

Run `python release/publish.py` to test a clean copy and build three ZIP files
under `dist/release/`. Review [the file list](release/files.txt) before publishing.
Add any new source files to that list explicitly. Do not include raw workspaces,
secrets or session traces.

For maintainers, the following command checks the signed-in GitHub and Hugging
Face accounts, publishes the public repositories, then updates only the
benchmark HTML on haiti.la. It requires Git, the GitHub CLI, the Python
environment described above, and SSH access to the site for the last step.

```bash
.venv/bin/python release/publish.py --live --update-site
```

The publisher expects GitHub `big-bert` and Hugging Face `bigberty`. It
exports a clean snapshot into the public Git history, leaving your local Git
settings unchanged. Omit `--update-site` to publish only to GitHub and the Hub.
Subsequent releases update the same repositories. Review the Space after the
static build completes. Never run the publisher with credentials on an untrusted checkout.

## Layout

```text
PROMPT-citadelle.md      the prompts, word for word
PROMPT-tap-tap.md
spec/models.json         subjects, models, the tool each runs in, effort, time limit
harness/run_model.py     one model, one shot
harness/hf_blender.py    GPU sandbox lifecycle and remote Blender command
harness/gpu/             remote installation and CUDA render check
harness/build_site.py    runs/ -> web/data/benchmark-data.json + web/runs/
runs/<subject>/<model>/  the folder each model left, plus meta.json (time, cost, tokens)
traces/<subject>/<tool>/ the full agent session of each run
web/                     the static site
legacy-image-track/      the earlier image-model version of this project, unused
```

## Before publishing traces

Session files hold the local username, paths and account details. The reference redacted those before publishing; do the same before `traces/` leaves this machine.

## Citation

```bibtex
@misc{citadellebench2026,
  title        = {Citadelle Benchmark},
  author       = {Martin, Bertrand and {MMPB Studio}},
  year         = {2026},
  howpublished = {\url{https://haiti.la/citadellebenchmark/}},
  note         = {Follows the process of One-Shot 3D Bench (cfahlgren1/oneshot-3d-bench)}
}
```
