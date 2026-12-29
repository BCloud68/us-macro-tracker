#!/bin/bash
# Double-click this file in Finder to refresh your US Macro & Market Dashboard
set -e

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

# Pick a Python 3 interpreter that has pandas & openpyxl installed
PYTHON_BIN=""
for cand in \
  "$DIR/.venv/bin/python3" \
  /opt/homebrew/bin/python3 \
  /usr/local/bin/python3 \
  /usr/bin/python3 \
  "$HOME"/.gemini/python-runtime/cpython-*/python/bin/python3
do
  if [ -x "$cand" ] && "$cand" -c "import pandas, openpyxl" >/dev/null 2>&1; then
    PYTHON_BIN="$cand"
    break
  fi
done

if [ -z "$PYTHON_BIN" ]; then
  echo "Setting up local Python virtual environment (.venv) for first-time standalone use..."
  /usr/bin/python3 -m venv "$DIR/.venv"
  "$DIR/.venv/bin/pip" install --quiet --upgrade pip pandas openpyxl
  PYTHON_BIN="$DIR/.venv/bin/python3"
fi

echo "Using Python: $PYTHON_BIN"
"$PYTHON_BIN" "$DIR/run_macro_tool.py" --no-cache

echo ""
echo "Opening dashboard in your browser..."
open "$DIR/output/macro_dashboard.html"
