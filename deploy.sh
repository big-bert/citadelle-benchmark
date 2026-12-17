#!/usr/bin/env bash
# Only publish this subdirectory. The haiti.la home page deploys separately.
set -euo pipefail
cd "$(dirname "$0")"

host=${DEPLOY_SSH:-myserver}
root=${DEPLOY_PATH:-/var/www/haitila}
dest="$host:${root%/}/citadellebenchmark/"
case "${1:-}" in
  ""|--dry-run) flags=(--dry-run) ;;
  --live) flags=() ;;
  --stage) dest="$PWD/dist/citadellebenchmark/"; flags=() ;;
  *) echo "Usage: ./deploy.sh [--dry-run|--stage|--live]" >&2; exit 2 ;;
esac
if [[ ${1:-} == --live ]]; then
  read -rp "Publish Citadelle Benchmark to $dest? [y/N] " ok
  [[ $ok == [yY] ]] || exit 1
fi
python3 harness/build_site.py
stage="$PWD/dist/citadellebenchmark"
mkdir -p "$stage/data"
cp web/{index.html,app.js,styles.css} "$stage/"
cp web/data/benchmark-data.json "$stage/data/"
rm -rf "$stage/runs"
if [[ -d web/runs ]]; then cp -R web/runs "$stage"; fi

echo "Target $dest"
if [[ ${1:-} != --stage ]]; then
  rsync -rtvzi "${flags[@]}" --delete-delay --chmod=D755,F644 \
    --include=/index.html --include=/app.js --include=/styles.css \
    --include=/data/ --include=/data/benchmark-data.json --include='/runs/***' \
    --exclude='*' "$stage/" "$dest"
fi
