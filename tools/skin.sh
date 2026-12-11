#!/bin/bash
# Redraw the skin art (tools/make_skin.py, in Docker with Pillow), rebuild both targets, render the preview.
set -e
P="$(cd "$(dirname "$0")/.." && pwd)"; MV="${MV:-$HOME/mpc-vst-plugins}"
docker run --rm -u "$(id -u):$(id -g)" -v "$MV":/mv:ro -v "$P":/p -w /p -e HOME=/tmp python:3.11-slim \
  sh -c 'pip install -q --target /tmp/pp pillow >/dev/null 2>&1; PYTHONPATH=/tmp/pp python3 tools/make_skin.py /mv/tools/html_art/fonts'
cd "$P"
"$MV/tools/build_port.sh" vst/vst.json all 2>&1 | grep -E "warning|exported|glibc|rror|skin:" || true
tools/preview.sh 2>&1 | tail -1
