"""Create a reproducible, self-contained pilot kit from the same pool as /read."""

import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

subprocess.run(["node", "panel.mjs"], cwd="web", check=True)
folder = Path("dist/panel")
kit = Path("artifacts/interlab/Hippocratic-reader-panel.zip")
with ZipFile(kit, "w") as archive:
    for name in ["Start here.txt", "manifest.json", "panel_results.py"] + [
        f"Reader-{n}{side}.html" for n in range(1, 5) for side in "AB"
    ]:
        archive.writestr(
            ZipInfo(name), (folder / name).read_bytes(), compress_type=ZIP_DEFLATED
        )
