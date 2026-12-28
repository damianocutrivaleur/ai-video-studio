#!/usr/bin/env bash
# macOS and Linux counterpart of run_light.ps1: runs a heavy command at the lowest priority, so the machine stays
# usable. Run one heavy job at a time.
#   run_light.sh [-c CORES] -- <program> [arguments...]
#   -c CORES  Linux only: logical processors to use, as taskset ranges ("4-11"). Default: the upper half.
# macOS: the job runs as a background task (taskpolicy -b) with nice 19; macOS has no per-core affinity.
set -euo pipefail
cores=""
if [[ "${1:-}" == "-c" ]]; then cores="$2"; shift 2; fi
[[ "${1:-}" == "--" ]] && shift
[[ $# -gt 0 ]] || { echo "usage: run_light.sh [-c CORES] -- <program> [arguments...]" >&2; exit 2; }

if [[ "$(uname)" == "Darwin" ]]; then
  exec taskpolicy -b nice -n 19 "$@"
fi
if command -v taskset >/dev/null 2>&1; then
  if [[ -z "$cores" ]]; then n=$(nproc); cores="$((n / 2))-$((n - 1))"; fi
  if command -v ionice >/dev/null 2>&1; then exec ionice -c 3 taskset -c "$cores" nice -n 19 "$@"; fi
  exec taskset -c "$cores" nice -n 19 "$@"
fi
exec nice -n 19 "$@"
