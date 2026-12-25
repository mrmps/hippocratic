"""Additional report strings and fractional screen sizes outside the design grid."""

import csv
from collections import Counter
from itertools import product

import screen
from press import FACES, OUT, evaluate, lab

if __name__ == "__main__":
    lab.TEXTS = screen.SAMPLES = ["5.4 MMOL/L", "0.076MG/HR"]
    screen.CELLS = list(product(screen.SAMPLES, (10.5, 11.5, 12.5, 13.5)))
    with screen.sync_playwright() as pw, (OUT / "validation.csv").open("w") as fp:
        browser = pw.chromium.launch()
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(
            [
                "font",
                "text",
                "size",
                "blur",
                "threshold",
                "pixels",
                "result",
                "width",
                "chromium",
                "sha256",
            ]
        )
        screen.evaluate(browser, w)
        browser.close()
    with (OUT / "validation-print.csv").open("w") as fp:
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(
            ["font", "text", "dpi", "pt", "profile", "result", "pixels", "clip16"]
        )
        for name in FACES:
            for row in evaluate(name):
                w.writerow([name, *row[2:]])
    for fn in ("validation", "validation-print"):
        with (OUT / f"{fn}.csv").open() as fp:
            data = list(csv.DictReader(fp))
        print(fn, Counter(r["font"] for r in data if r["result"] == "clear"))
        print(
            [
                r
                for r in data
                if r["font"] == "Hippocratic Label"
                and (r["result"] != "clear" or r.get("clip16") == "1")
            ][:2]
        )
