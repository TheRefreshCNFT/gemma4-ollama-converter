#!/bin/bash
# Change directory to the script's location
cd "$(dirname "$0")"
# Activate virtual environment and launch app
source venv/bin/activate
python src/app.py
