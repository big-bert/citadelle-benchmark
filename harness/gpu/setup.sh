#!/bin/bash
# Executed only in the dedicated Hugging Face sandbox.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y --no-install-recommends ca-certificates curl xz-utils libgl1 libegl1 \
    libx11-6 libxi6 libxrender1 libxfixes3 libxkbcommon0 libxext6 libxrandr2 \
    libxxf86vm1 libsm6 libdbus-1-3 libfontconfig1 libgomp1 libwayland-client0
cd /tmp
release=https://download.blender.org/release/Blender5.3
archive=blender-5.3.0-linux-x64.tar.xz
curl -fsSL --retry 3 "$release/blender-5.3.0.sha256" -o blender.sha256
curl -fsSL --retry 3 "$release/$archive" -o "$archive"
awk -v file="$archive" '$2 == file || $2 == "*"file {print $1 "  " file}' blender.sha256 | sha256sum -c -
mkdir -p /opt/blender /work
tar -xJf "$archive" --strip-components=1 -C /opt/blender
rm "$archive"
/opt/blender/blender --version
