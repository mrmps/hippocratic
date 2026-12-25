"""Monitor pixel contact between uppercase unit characters."""

import csv
from itertools import product

from PIL import Image
from press import FACES, OUT, REPORTS, lab


def check(name):
    face = lab.shape(FACES[name], False)
    for text, pt, dpi in product(REPORTS, (5, 5.5, 6, 6.5, 7, 7.5, 8), (203, 300)):
        for i in range(1, len(text)):
            if not all(c.isalpha() or c == "/" for c in text[i - 1 : i + 1]):
                continue
            pair = []
            for j in (i - 1, i):
                line = "." + text[j]
                one = (
                    face[0],
                    face[1],
                    {line: [face[2][text][text.index(".")], face[2][text][j]]},
                )
                pair.append(lab.render(one, line, dpi, pt)[1][1])
            for profile in ("clean", "copy", "spread"):
                a, b = [lab.thermal(im, profile) for im in pair]
                near = lab.np.asarray(
                    Image.fromarray(a.astype("uint8")).filter(
                        lab.ImageFilter.MaxFilter(3)
                    )
                )
                yield (
                    name,
                    text,
                    i,
                    pt,
                    dpi,
                    profile,
                    int((near & b).any()),
                    int(not a.any() or not b.any()),
                )


if __name__ == "__main__":
    with (OUT / "units.csv").open("w") as file:
        w = csv.writer(file, lineterminator="\n")
        w.writerow(["font", "text", "index", "pt", "dpi", "profile", "touch", "gone"])
        for name in ("Hippocratic", "Hippocratic Label"):
            data = list(check(name))
            w.writerows(data)
            print(name, len(data), sum(r[-2] for r in data), sum(r[-1] for r in data))
