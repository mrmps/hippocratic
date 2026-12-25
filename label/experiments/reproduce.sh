set -eu
cd "$(dirname "$0")"
uv venv --python 3.12 --allow-existing
uv pip install -r requirements.txt
npm ci --no-audit --no-fund
./node_modules/.bin/tla split.tla.ts > split.log 2>&1 || grep 'violated' split.log
./node_modules/.bin/tla passive.tla.ts > passive.log 2>&1
.venv/bin/python shaping.py | tee shaping.log
.venv/bin/python lab.py
.venv/bin/python example.py
.venv/bin/python check.py | tee check.log
.venv/bin/python pack.py
