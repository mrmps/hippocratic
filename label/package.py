"""Create a deterministic font-only download with its license."""

from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

folder = Path("fonts")
members = ["OFL.txt", "INSTALL.txt", "hippocratic.css"] + [
    f"Hippocratic-{s}.{ext}" for s in ["Regular", "Bold"] for ext in ["ttf", "woff2"]
]
with ZipFile(folder / "Hippocratic.zip", "w") as archive:
    for member in members:
        archive.writestr(
            ZipInfo(member), (folder / member).read_bytes(), compress_type=ZIP_DEFLATED
        )
Path("artifacts").mkdir(exist_ok=True)
checksums = [
    f"{sha256(path.read_bytes()).hexdigest()}  {path}"
    for path in [folder / name for name in members + ["Hippocratic.zip"]]
]
Path("artifacts/SHA256SUMS").write_text("\n".join(checksums) + "\n")
