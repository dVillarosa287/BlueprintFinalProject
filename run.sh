#!/usr/bin/env bash
# =====================================================================
# run.sh - one file to set up and start the whole project.
#
# Usage (from the project folder):
#   ./run.sh              -> sets everything up (first time) and starts the app
#   ./run.sh setup        -> only installs everything, doesn't start
#   ./run.sh test         -> runs the backend tests
#   ./run.sh analyze AAPL -> runs the stock analysis in the terminal (no login needed)
#   ./run.sh keys         -> re-enter your Supabase URL and secret key
#
# What it does for you:
#   1. checks Python is installed
#   2. downloads Node.js into .tools/ if you don't have it (no admin password needed)
#   3. creates the Python virtual environment and installs requirements
#   4. runs "npm install" for the frontend
#   5. asks for your Supabase keys the first time and saves them to backend/.env
#   6. starts the backend (port 8000) and frontend (port 3000) together
#      -> press Ctrl+C once to stop both
# =====================================================================

set -euo pipefail

# always work from the folder this script is in, no matter where you run it from
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"
TOOLS="$ROOT/.tools"
NODE_VERSION="22.11.0"   # Node LTS version we download if you don't have Node

# ---------- little helpers for colored output ----------
say()  { printf "\033[1;34m==>\033[0m %s\n" "$1"; }
ok()   { printf "\033[1;32m ✓\033[0m %s\n" "$1"; }
warn() { printf "\033[1;33m !\033[0m %s\n" "$1"; }
fail() { printf "\033[1;31m ✗ %s\033[0m\n" "$1"; exit 1; }


# ---------------------------------------------------------------------
# check_python: makes sure python3 exists and is version 3.10 or newer
# (we use the "str | None" type syntax, which needs 3.10+)
# ---------------------------------------------------------------------
check_python() {
  command -v python3 >/dev/null 2>&1 || fail "Python 3 is not installed. Get it from https://www.python.org/downloads/"
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' \
    || fail "Python 3.10 or newer is needed (you have $(python3 --version))."
  ok "Python $(python3 --version | cut -d' ' -f2)"
}


# ---------------------------------------------------------------------
# setup_node: uses your Node if it's v18+, otherwise downloads a private
# copy into .tools/ and adds it to PATH just for this script.
# ---------------------------------------------------------------------
setup_node() {
  # if we downloaded Node before, use that copy
  if [ -d "$TOOLS/node/bin" ]; then
    export PATH="$TOOLS/node/bin:$PATH"
  fi

  if command -v node >/dev/null 2>&1; then
    local major
    major="$(node -p 'process.versions.node.split(".")[0]')"
    if [ "$major" -ge 18 ]; then
      ok "Node $(node --version)"
      return
    fi
    warn "Your Node $(node --version) is too old, downloading a newer one into .tools/"
  else
    say "Node.js not found - downloading Node $NODE_VERSION into .tools/ (one time only)"
  fi

  # figure out which download matches this computer
  local os arch
  case "$(uname -s)" in
    Darwin) os="darwin" ;;
    Linux)  os="linux" ;;
    *) fail "Unsupported OS. Install Node 18+ yourself from https://nodejs.org" ;;
  esac
  case "$(uname -m)" in
    arm64|aarch64) arch="arm64" ;;
    x86_64)        arch="x64" ;;
    *) fail "Unsupported CPU. Install Node 18+ yourself from https://nodejs.org" ;;
  esac

  local name="node-v$NODE_VERSION-$os-$arch"
  local url="https://nodejs.org/dist/v$NODE_VERSION"
  local tmp
  tmp="$(mktemp -d)"

  curl -fsSL "$url/$name.tar.gz" -o "$tmp/$name.tar.gz" || fail "Couldn't download Node. Check your internet."
  curl -fsSL "$url/SHASUMS256.txt" -o "$tmp/SHASUMS256.txt" || fail "Couldn't download Node checksums."

  # make sure the download wasn't corrupted or tampered with
  local expected actual
  expected="$(grep " $name.tar.gz\$" "$tmp/SHASUMS256.txt" | cut -d' ' -f1)"
  actual="$(shasum -a 256 "$tmp/$name.tar.gz" | cut -d' ' -f1)"
  [ -n "$expected" ] && [ "$expected" = "$actual" ] || fail "Node download checksum didn't match - try again."

  mkdir -p "$TOOLS"
  rm -rf "$TOOLS/node"
  tar -xzf "$tmp/$name.tar.gz" -C "$TOOLS"
  mv "$TOOLS/$name" "$TOOLS/node"
  rm -rf "$tmp"

  export PATH="$TOOLS/node/bin:$PATH"
  ok "Node $(node --version) installed in .tools/node"
}


# ---------------------------------------------------------------------
# setup_backend: makes the Python virtual environment and installs the
# requirements. It only reinstalls when requirements.txt changes, so
# running the script again is fast.
# ---------------------------------------------------------------------
setup_backend() {
  if [ ! -x "$BACKEND/.venv/bin/python" ]; then
    say "Creating Python virtual environment"
    python3 -m venv "$BACKEND/.venv"
  fi

  local stamp="$BACKEND/.venv/.installed"
  if [ ! -f "$stamp" ] || [ "$BACKEND/requirements.txt" -nt "$stamp" ]; then
    say "Installing Python packages (this takes a minute the first time)"
    "$BACKEND/.venv/bin/python" -m pip install --quiet --upgrade pip
    "$BACKEND/.venv/bin/python" -m pip install --quiet -r "$BACKEND/requirements.txt"
    touch "$stamp"
  fi
  ok "Backend packages ready"
}


# ---------------------------------------------------------------------
# setup_frontend: runs npm install, but only when package.json changed
# ---------------------------------------------------------------------
setup_frontend() {
  local stamp="$FRONTEND/node_modules/.installed"
  if [ ! -f "$stamp" ] || [ "$FRONTEND/package.json" -nt "$stamp" ]; then
    say "Installing frontend packages (this takes a minute the first time)"
    (cd "$FRONTEND" && npm install --no-fund --no-audit --loglevel=error)
    touch "$stamp"
  fi
  ok "Frontend packages ready"
}


# ---------------------------------------------------------------------
# ask_for_keys: asks for the Supabase URL + SECRET key and saves them in
# backend/.env. (Supabase dashboard -> Project Settings -> API)
# The frontend never gets these keys - only the backend talks to Supabase.
# ---------------------------------------------------------------------
ask_for_keys() {
  echo
  say "Supabase keys needed (Supabase dashboard -> Project Settings -> API)"
  local url key
  read -r -p "   Project URL (https://xxxx.supabase.co): " url
  read -r -s -p "   SECRET key (service_role / secret - NOT the anon key): " key
  echo   # read -s hides what you type, so add the missing newline
  url="${url%/}"          # remove a trailing slash if there is one
  url="${url%/rest/v1}"   # the supabase library adds /rest/v1 itself, so drop it if pasted

  [[ "$url" == https://* ]] || fail "The URL should start with https://"
  [ -n "$key" ] || fail "The key can't be empty."

  cat > "$BACKEND/.env" <<EOF
SUPABASE_URL=$url
SUPABASE_SECRET_KEY=$key
FRONTEND_URL=http://localhost:3000
DEFAULT_BENCHMARK=SPY
SESSION_DAYS=7
EOF
  chmod 600 "$BACKEND/.env"   # only your user account can read this file
  ok "Saved keys to backend/.env"
}

# makes sure both .env files exist (only asks you for keys if they're missing)
check_keys() {
  if [ ! -f "$BACKEND/.env" ] || ! grep -q '^SUPABASE_SECRET_KEY=' "$BACKEND/.env"; then
    ask_for_keys
  else
    ok "Supabase keys found"
  fi

  # the frontend only needs the backend's address, so we write it automatically
  if [ ! -f "$FRONTEND/.env.local" ]; then
    echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > "$FRONTEND/.env.local"
  fi
}


# ---------------------------------------------------------------------
# start_app: starts the backend and frontend at the same time.
# "trap" makes sure Ctrl+C stops BOTH of them, not just one.
# ---------------------------------------------------------------------
start_app() {
  echo
  say "Starting backend on http://localhost:8000  (API docs: http://localhost:8000/docs)"
  (cd "$BACKEND" && exec .venv/bin/python -m uvicorn app.main:app --reload --port 8000) &
  local backend_pid=$!

  say "Starting frontend on http://localhost:3000"
  (cd "$FRONTEND" && exec npm run dev -- --port 3000) &
  local frontend_pid=$!

  # when you press Ctrl+C, stop both servers and their child processes
  trap 'echo; say "Stopping..."; kill $backend_pid $frontend_pid 2>/dev/null; pkill -P $backend_pid 2>/dev/null; pkill -P $frontend_pid 2>/dev/null; exit 0' INT TERM

  echo
  ok "Open http://localhost:3000 in your browser. Press Ctrl+C to stop."
  echo

  # if either server crashes, stop the other one too
  while kill -0 $backend_pid 2>/dev/null && kill -0 $frontend_pid 2>/dev/null; do
    sleep 1
  done
  warn "One of the servers stopped - shutting down the other one."
  kill $backend_pid $frontend_pid 2>/dev/null || true
  exit 1
}


# =====================================================================
# MAIN - decide what to do based on the first word after ./run.sh
# =====================================================================
command="${1:-start}"

case "$command" in
  start)
    check_python
    setup_node
    setup_backend
    setup_frontend
    check_keys
    start_app
    ;;
  setup)
    check_python
    setup_node
    setup_backend
    setup_frontend
    check_keys
    ok "Setup done! Now run: ./run.sh"
    ;;
  test)
    check_python
    setup_backend
    (cd "$BACKEND" && .venv/bin/python -m pytest -v)
    ;;
  analyze)
    check_python
    setup_backend
    shift
    [ $# -ge 1 ] || fail "Give a ticker, e.g.  ./run.sh analyze AAPL"
    (cd "$BACKEND" && .venv/bin/python run_pipeline.py "$@")
    ;;
  keys)
    ask_for_keys
    ;;
  *)
    echo "Usage: ./run.sh [start | setup | test | analyze TICKER | keys]"
    exit 1
    ;;
esac
