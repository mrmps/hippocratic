"""Run from the repository root after installing requirements and Playwright."""

import subprocess
import sys

if not __debug__:
    raise RuntimeError("Validation requires Python assertions enabled")
for step in (
    ["build.py"],
    ["tests/shaping.py"],
    ["tests/ink.py"],
    ["tests/contextual.py"],
    ["tests/browser.py", "--all"],
    ["tests/examples.py"],
    ["maude/evaluate.py"],
    ["maude/evaluate.py", "--cases", "maude/probes.json", "--out", "artifacts/probes.json"],
    ["maude/preview.py"],
    ["package.py"],
):
    subprocess.run([sys.executable, *step], check=True)
