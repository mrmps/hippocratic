from pathlib import Path
Path('Trial.html').write_text(Path('index.html').read_text().replace('<link rel="stylesheet" href="dots.css">','<style>'+Path('dots.css').read_text()+'</style>'))
