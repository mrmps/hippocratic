"""Run the scene audit with exactly the downloadable research fonts."""

import asyncio
import shutil
from pathlib import Path

from misread_fit import WEB, main

folder = WEB / "research"
folder.mkdir(exist_ok=True)
for weight in [400, 700]:
    shutil.copy(
        f"fonts/research/Research-{weight}.woff2", folder / f"trial-{weight}.woff2"
    )
asyncio.run(main("research", Path("fonts/research")))
