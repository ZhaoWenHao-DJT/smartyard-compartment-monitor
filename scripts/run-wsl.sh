#!/usr/bin/env bash
set -euo pipefail
mkdir -p /root/yard_ws/src evidence
cp -r src/. /root/yard_ws/src/
export YARD_EVIDENCE="$PWD/evidence"
xvfb-run -a -s '-screen 0 1400x900x24' bash scripts/capture-demo.sh
