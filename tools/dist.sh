#!/bin/bash
# Assemble ready-to-copy plugin folders per MPC generation in dist/ (run after build_port.sh ... all).
# Each folder gets a plugin.json (Akai's plugin folder format, same keys as mpc-vst-plugins tools/release.py writes):
# MPC OS 3.10.1+ only lists a "VST2 Plugins/<Manufacturer> - VST - <Name>/" folder that has one.
set -e
cd "$(dirname "$0")/.."
N="3DTHC - VST - SpreadX"
S="vst/build/skin/$N"
rm -rf dist; mkdir -p dist/Gen1-armv7 dist/Gen2-aarch64

plugin_json() {   # $1 = file32 | file64
  cat <<JSON
{
  "name": "SpreadX",
  "manufacturer": "3DTHC",
  "version": "1.0.1",
  "format": "vst2",
  "kind": "effect",
  "uid": "0x56537072",
  "category": "Effect",
  "numInputs": 2,
  "numOutputs": 2,
  "$1": "spreadx.so",
  "description": "Stereo widener: LFO-modulated channel delay with Rate, Intensity, Channel Delay and Mix."
}
JSON
}

cp -r "$S" dist/Gen1-armv7/;   cp vst/build/spreadx.so "dist/Gen1-armv7/$N/"
plugin_json file32 > "dist/Gen1-armv7/$N/plugin.json"
cp -r "$S" dist/Gen2-aarch64/; cp vst/build/aarch64/spreadx.so "dist/Gen2-aarch64/$N/"
plugin_json file64 > "dist/Gen2-aarch64/$N/plugin.json"
file dist/*/*/spreadx.so | sed 's/, BuildID.*//'
