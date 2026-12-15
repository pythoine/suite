#!/usr/bin/env bash
set -Eeuo pipefail
export PYTHONDONTWRITEBYTECODE=1
PROGRAM_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
PROJECT_ROOT="$(cd -- "$PROGRAM_ROOT/.." && pwd -P)"
VERSION="1.3.6"
TEMP="$(mktemp -d -t suitex10-qa-XXXXXXXX)"
trap 'rm -rf -- "$TEMP"' EXIT
export XDG_CONFIG_HOME="$TEMP/xdg-config"
export XDG_DATA_HOME="$TEMP/xdg-data"
mkdir -p "$XDG_CONFIG_HOME" "$XDG_DATA_HOME"
PYTHONPYCACHEPREFIX="$TEMP/python-bytecode" python3 -m compileall -q "$PROJECT_ROOT/main.py" "$PROGRAM_ROOT"
echo 'PASS: Python source compilation'
(cd "$PROJECT_ROOT" && python3 main.py --version) | grep -Fx "Suite Pythoine $VERSION" >/dev/null
echo 'PASS: Portable version launcher'
bash -n "$PROGRAM_ROOT/portable/run-suite-pythoine.sh"
test ! -e "$PROGRAM_ROOT/packaging"
echo 'PASS: Portable runner syntax and retired per-app packaging absence'
(cd "$PROJECT_ROOT" && python3 -m suite_pythoine.tools.release_check)
echo 'PASS: Scoped headless ZIP contract checks (see qualification report)'
printf 'PASS: Suite Pythoine %s candidate static QA completed\n' "$VERSION"
