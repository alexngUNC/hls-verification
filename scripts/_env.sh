#!/usr/bin/env bash
# Source only local user configuration; never commit machine-specific values.
HLS_REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ -f "$HLS_REPO_ROOT/configs/local.env" ]]; then source "$HLS_REPO_ROOT/configs/local.env"; fi
export HLS_VERIFY_ROOT="$HLS_REPO_ROOT"
export BALSA_REPO="$HLS_REPO_ROOT/third_party/balsa"
export BALSAHOME="${BALSAHOME:-$HLS_REPO_ROOT/build/balsa}"
export FLAXC="${FLAXC:-$HLS_REPO_ROOT/build/flaxc/flaxc}"
export PATH="$BALSAHOME/bin:$PATH"
export GUILE_AUTO_COMPILE=0
