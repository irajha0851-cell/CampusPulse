#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

source .venv/bin/activate
echo "Installing or checking dependencies..."
python -m pip install -r requirements.txt

echo ""
echo "Campus Pulse is starting at http://127.0.0.1:5000"
echo "Press Ctrl+C to stop the server."
python app.py
