#!/bin/sh
set -eu
python paper/label.py
python paper/press.py
python paper/screen.py
python paper/units.py
python paper/validation.py
python paper/report.py
python paper/bottles.py
