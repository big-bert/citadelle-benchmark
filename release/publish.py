#!/usr/bin/env python3
"""Build a public protocol release. Network writes require --live."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
GH_USER = "big-bert"
HF_USER = "bigberty"
SLUG = "citadelle-benchmark"
GITHUB = f"{GH_USER}/{SLUG}"
HUB = f"{HF_USER}/{SLUG}"
WEB = "https://haiti.la/citadellebenchmark/"
MESSAGE = "Publish Citadelle Benchmark research protocol, prompts and reproducible runner"
ARCHIVE = f"{SLUG}-source.zip"
SECRET = re.compile(rb"(?:gh[pousr]_|github_pat_|hf_|sk-(?:proj-)?)[A-Za-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----")


def source_files(root):
    for name in (root / "release/files.txt").read_text().splitlines():
        path = root / name
        if Path(name).is_absolute() or path.resolve() != path or not path.is_file():
            raise ValueError(f"Invalid source path: {name}")
        if SECRET.search(path.read_bytes()):
            raise ValueError(f"Possible credential in {name}")
        yield name


def build(root, dest):
    """Use a fresh export with no local git history, model workspaces or credentials."""
    source, dataset, space = (dest / d for d in ("github", "dataset", "space"))
    for d in (source, dataset, space):
        d.mkdir(parents=True)
    names = list(source_files(root))
    with ZipFile(space / ARCHIVE, "w") as archive:
        for name in names:
            target = source / name
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copy(root / name, target)
            entry = ZipInfo(f"{SLUG}/{name}")
            entry.external_attr = (stat.S_IFREG | stat.S_IMODE(target.stat().st_mode)) << 16
            archive.writestr(entry, target.read_bytes(), compress_type=ZIP_DEFLATED)

    for folder, card in [(dataset, "dataset.md"), (space, "space.md")]:
        shutil.copy(source / "release" / card, folder / "README.md")
        shutil.copy(source / "DATA_LICENSE", folder)
    shutil.copy(source / "LICENSE", space)
    shutil.copy(source / "spec/models.json", dataset)
    spec = json.loads((dataset / "models.json").read_text())
    with (dataset / "prompts.jsonl").open("w", encoding="utf-8") as out:
        for subject in spec["subjects"]:
            name = subject["prompt_file"]
            if name not in names:
                raise ValueError("Unlisted prompt")
            shutil.copy(source / name, dataset)
            prompt = (dataset / name).read_text(encoding="utf-8").strip()
            row = {"subject": subject["id"], "name": subject["name"], "prompt": prompt,
                   "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                   "time_limit_minutes": spec["time_limit_minutes"], "reasoning_effort": spec["reasoning_effort"]}
            print(json.dumps(row, ensure_ascii=False), file=out)

    # Build from the exported tree, which contains no unreviewed runs.
    subprocess.run([sys.executable, "-B", "harness/build_site.py"], cwd=source, check=True)
    for name in ("app.js", "styles.css", "index.html", "data/benchmark-data.json"):
        (space / name).parent.mkdir(exist_ok=True)
        shutil.copy(source / "web" / name, space / name)
    (source / "web/data/benchmark-data.json").unlink()
    print(f"Prepared {len(names)} source files, {len(spec['subjects'])} prompts and a static Space.")


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True).strip()


def publish_github(source, user_id):
    """Push from a clean Git tree. Never expose the workstation's Git identity or history."""
    url = f"https://github.com/{GITHUB}"
    endpoint = f"repos/{GITHUB}"
    existing = subprocess.run(["gh", "api", endpoint], capture_output=True, text=True)
    if existing.returncode:
        if "HTTP 404" not in existing.stderr:
            raise RuntimeError(f"Cannot inspect {GITHUB}: {existing.stderr.strip()}")
        gh("repo", "create", GITHUB, "--public", "--homepage", WEB, "--description",
           "One-shot Blender benchmark for AI agents, Haitian architecture and cultural heritage.")
    else:
        info = json.loads(existing.stdout)
        if info["private"] or (info["homepage"] or "").rstrip("/") != WEB.rstrip("/") or info["full_name"] != GITHUB:
            raise RuntimeError(f"Refusing to overwrite an unrelated or private repository: {GITHUB}")

    def git(*args):
        return subprocess.check_output(
            ["git", "-c", "credential.helper=", "-c", "credential.https://github.com.helper=!gh auth git-credential",
             "-c", "commit.gpgsign=false", *args], cwd=source, text=True).strip()

    git("init", "-q", "-b", "main")
    git("remote", "add", "origin", url + ".git")
    if git("ls-remote", "--heads", "origin", "main"):
        git("fetch", "--depth=1", "origin", "main")
        # Keep remote history and additions. A normal push also rejects concurrent changes.
        git("reset", "--soft", "FETCH_HEAD")
        git("read-tree", "HEAD")
    git("add", "--force", "--", *source_files(source))
    if git("diff", "--cached", "--name-only"):
        git("-c", f"user.name={GH_USER}", "-c", f"user.email={user_id}+{GH_USER}@users.noreply.github.com",
            "commit", "-q", "-m", MESSAGE)
        git("push", "origin", "main")
    info = json.loads(gh("api", endpoint))
    if info["visibility"] != "public" or gh("api", endpoint + "/commits/main", "--jq", ".sha") != git("rev-parse", "HEAD"):
        raise RuntimeError("Unable to verify public GitHub commit")
    print(f"Verified {url} at {git('rev-parse', '--short', 'HEAD')}")


def publish_hub(api, kind, folder):
    from huggingface_hub import HfApi
    from huggingface_hub.errors import RepositoryNotFoundError
    target = dict(repo_id=HUB, repo_type=kind)
    try:
        info = api.repo_info(**target)
    except RepositoryNotFoundError:
        api.create_repo(**target, private=False, space_sdk="static" if kind == "space" else None)
        info = api.repo_info(**target)
    if info.private or info.id != HUB or (kind == "space" and info.sdk != "static"):
        raise RuntimeError(f"Refusing to overwrite unexpected {kind} {HUB}")
    current = {item.rfilename for item in info.siblings or []}
    marker = ARCHIVE if kind == "space" else "PROMPT-citadelle.md"
    if current - {".gitattributes", "README.md"} and marker not in current:
        raise RuntimeError(f"Unrecognized existing {kind} {HUB}")
    commit = api.upload_folder(**target, folder_path=folder, commit_message=MESSAGE, parent_commit=info.sha)
    public = HfApi(token=False).repo_info(**target)
    expected = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
    if public.private or public.sha != commit.oid or not expected.issubset({f.rfilename for f in public.siblings or []}):
        raise RuntimeError(f"Incomplete public {kind} upload")
    print(f"Verified public files at https://huggingface.co/{kind}s/{HUB}")


def publish(dest):
    from huggingface_hub import HfApi
    api = HfApi()
    problems = []
    try:
        user = json.loads(gh("api", "user"))
        if user["login"] != GH_USER:
            problems.append(f"Expected gh account {GH_USER}.")
    except (OSError, ValueError, subprocess.CalledProcessError):
        problems.append("GitHub account check failed. Check connectivity and gh auth status.")
    try:
        if api.whoami()["name"] != HF_USER:
            problems.append(f"Expected Hugging Face account {HF_USER}.")
    except Exception as exc:
        problems.append(f"Hugging Face account check failed ({type(exc).__name__}). Check hf auth whoami.")
    if problems:
        sys.exit("\n".join(problems))
    publish_github(dest / "github", user["id"])
    publish_hub(api, "dataset", dest / "dataset")
    publish_hub(api, "space", dest / "space")


def update_site(page):
    """Only update benchmark HTML. Never delete or sync results from the protocol export."""
    host = os.environ.get("DEPLOY_SSH", "myserver")
    root = os.environ.get("DEPLOY_PATH", "/var/www/haitila").rstrip("/")
    dest = f"{host}:{root}/citadellebenchmark/index.html"
    subprocess.run(["rsync", "-cz", "--chmod=F644", str(page), dest], check=True)
    with urlopen(WEB + "?source=" + hashlib.sha256(page.read_bytes()).hexdigest()[:12], timeout=20) as res:
        public = res.read().decode()
    for link in (f"github.com/{GITHUB}", f"huggingface.co/datasets/{HUB}", f"huggingface.co/spaces/{HUB}"):
        if link not in public:
            raise RuntimeError(f"Unable to verify {link} on {WEB}")
    print(f"Verified all three links at {WEB}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help=f"publish public GitHub {GITHUB} and Hub dataset + Space {HUB}")
    parser.add_argument("--update-site", action="store_true", help="also update the benchmark index on haiti.la after publication")
    args = parser.parse_args()
    if args.update_site and not args.live:
        parser.error("--update-site requires --live")
    output = ROOT / "dist/release"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)
        build(ROOT, dest)
        subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-b"], cwd=dest / "github", check=True)
        for folder in ("github", "dataset", "space"):
            shutil.make_archive(str(output / folder), "zip", dest / folder)
        print(f"Validated release archives in {output}", flush=True)
        if args.live:
            publish(dest)
            if args.update_site:
                update_site(dest / "space/index.html")


if __name__ == "__main__":
    main()
