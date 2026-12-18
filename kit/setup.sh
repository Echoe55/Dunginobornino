#!/bin/sh
# macOS and Linux: finds or installs Python, then hands over to kit/setup/main.py. Takes the same options as setup.cmd: see README.md.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)

# a Python that is new enough AND can make environments: some systems leave that part out
find_python() {
  for p in python3 python3.14 python3.13 python3.12 python3.11 python3.10 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
    if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys, ensurepip, venv; sys.exit(sys.version_info < (3, 10))' >/dev/null 2>&1; then
      echo "$p"
      return
    fi
  done
}

install_command() {
  if command -v brew >/dev/null 2>&1; then echo "brew install python"
  elif command -v apt-get >/dev/null 2>&1; then echo "sudo apt-get install -y python3 python3-venv"
  elif command -v dnf >/dev/null 2>&1; then echo "sudo dnf install -y python3"
  elif command -v pacman >/dev/null 2>&1; then echo "sudo pacman -S --noconfirm --needed python"
  fi
}

venv_python="$root/.venv/bin/python"
if [ ! -x "$venv_python" ]; then
  python=$(find_python)
  if [ -z "$python" ]; then
    echo "Python 3.10 or newer, with venv, is needed and was not found."
    install=$(install_command)
    if [ -z "$install" ]; then echo "Install it, then run this again. On a Mac: https://brew.sh or https://python.org"; exit 1; fi
    case " $* " in
      *" --yes "*) ;;
      *) printf 'Run "%s" now? y or n: ' "$install"; read -r answer; case "$answer" in y*|Y*) ;; *) exit 1 ;; esac ;;
    esac
    $install
    python=$(find_python)
    if [ -z "$python" ]; then echo "Python is still not found. Open a new terminal and run setup again."; exit 1; fi
  fi
  echo "Preparing Python ..."
  "$python" -m venv "$root/.venv"
fi
"$venv_python" -m pip install --quiet --disable-pip-version-check -r "$root/kit/requirements.txt"
exec "$venv_python" "$root/kit/setup/main.py" "$@"
