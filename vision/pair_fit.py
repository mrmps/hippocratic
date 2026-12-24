"""Export the research trial in a separate family and check all 583 legacy placements."""

import asyncio
import json
import shutil
from zipfile import ZIP_DEFLATED, ZipFile

from misread_fit import WEB, main
from misread_report import trial_fonts
from pair_data import OUT

params = json.loads((OUT / "selection.json").read_text())[0]["params"]
folder = WEB / "decisions"
folder.mkdir(exist_ok=True, parents=True)
trial_fonts("D01", params, folder)
asyncio.run(main("decisions", OUT))
with ZipFile(OUT / "D01.zip", "w", ZIP_DEFLATED) as z:
    for weight in [400, 700]:
        z.write(folder / f"trial-{weight}.woff2", f"HippocraticTrialD01-{weight}.woff2")
    z.write("fonts/nova/OFL.txt", "OFL.txt")
    z.write(OUT / "fit.json", "fit.json")
    z.write(OUT / "selection.json", "selection.json")
shutil.copyfile(OUT / "D01.zip", folder / "D01.zip")
