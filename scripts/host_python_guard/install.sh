#!/bin/sh
# Installs the host Python guard: each name below becomes a symlink to shim.sh in a directory at the front of PATH (default ~/.local/bin), so a
# host interpreter or Python tool cannot run by accident. Usage: install.sh [target-directory]; install.sh --uninstall [target-directory].
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
names="python python3 pip pip3 pytest ruff mypy black isort flake8 pylint bandit coverage uv pipx"
if [ "${1:-}" = "--uninstall" ]; then
  target=${2:-$HOME/.local/bin}
  for name in $names; do
    if [ -L "$target/$name" ] && [ "$(readlink "$target/$name")" = "$here/shim.sh" ]; then rm -f "$target/$name"; fi
  done
  printf 'host python guard removed from %s\n' "$target"
  exit 0
fi
target=${1:-$HOME/.local/bin}
mkdir -p "$target"
chmod +x "$here/shim.sh"
for name in $names; do
  ln -sf "$here/shim.sh" "$target/$name"
done
printf 'host python guard installed in %s\n' "$target"
