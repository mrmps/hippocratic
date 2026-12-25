from pathlib import Path
from hashlib import sha256
from base64 import b64encode

here = Path(__file__).resolve().parent
font = (here.parent / 'out/Hippocratic.ttf').read_bytes()
page = (here / 'template.html').read_text()
(here / 'Trial.html').write_text(page.replace('FONT_BYTES', b64encode(font).decode()).replace('FONT_ID', sha256(font).hexdigest()))
