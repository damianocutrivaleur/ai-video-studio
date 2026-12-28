#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
action=setup
if [ "${1:-}" = "--tools" ]; then
  shift
  command -v brew >/dev/null || { echo "Install Homebrew first. See SETUP.md." >&2; exit 1; }
  brew install python@3.13 python-tk@3.13 ffmpeg
  case " $* " in *" --motion "*) command -v npm >/dev/null || brew install node;; esac
fi
case "${1:-}" in setup|check|studio) action=$1; shift;; esac
for py in python3.13 python3.12 python3.11 python3.14 python3; do
  if command -v "$py" >/dev/null && "$py" -c 'import sys; sys.exit(sys.version_info < (3,11))'; then
    exec "$py" -B "$root/kit.py" "$action" "$@"
  fi
done
echo 'Install Python 3.13 with Tk. See SETUP.md.' >&2
exit 1
