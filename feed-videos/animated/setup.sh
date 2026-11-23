#!/bin/bash
# Build tools for The Good Grade animated story videos (Cairo drawing + Kokoro ONNX voice).
# The torch-based Kokoro does not install on Python 3.13 here; kokoro-onnx uses the same voices.
set -e
pip install --break-system-packages -q pycairo soundfile kokoro-onnx scipy pillow numpy 2>&1 | grep -v WARNING || true
mkdir -p /home/claude/kk
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -s /home/claude/kk/$f ] || curl -sSL -o /home/claude/kk/$f https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f
done
python3 -c "import cairo; from kokoro_onnx import Kokoro; print('ANIMATED setup OK')"
