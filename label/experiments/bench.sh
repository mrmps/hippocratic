#!/bin/bash
set -eu
cd "$(dirname "$0")"
uv venv --python 3.12 --allow-existing
uv pip install -r requirements.txt
export PATH="$PWD/.venv/bin:$PATH"
python climb.py
python layout.py
python human/pack.py
python human/verify.py
python human/analyze.py human/synthetic.json
python field/verify.py
(cd compute && python build.py && python evaluate.py)
python report.py
