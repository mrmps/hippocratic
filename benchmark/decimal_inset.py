"""Keep Compact widths while shortening the flag of the pre-period digit."""

import json

from decimal_ablation import label
from decimal_pair import simulator
from decimal_search import IM, ROOT, SIZES, e


def search():
    rows = []
    for inset in [48, 80, 112, 144, 176, 208, 240]:
        for i, t in enumerate(
            [
                "1.8",
                "1.8",
                "1.8",
                "1.8",
                "1.68 mmol/L",
                "1.95 kg",
                "21.7 mL/h",
                "1.83 mCi",
                "11.7",
            ]
            * 2
        ):
            key = e.render(
                (65000 + i, {"text": t.replace("1.", "\ue001.")}, inset),
                views=[SIZES[-1]],
                get_face=lambda x, w: simulator(w, x),
                inputs=IM,
                ocr=False,
            )[0][0]
            rows.append({"inset": inset, "text": t, "key": key})
    label(rows)

    def score(x):
        losses = [
            sum(
                (d[m] != d["text"]) + 2 * (d[m] == d["text"].replace(".", ""))
                for d in rows
                if d["inset"] == x
            )
            for m in e.MODELS
        ]
        return sum(losses), max(losses), x

    ranking = sorted(score(i) for i in {r["inset"] for r in rows})
    print(ranking, flush=True)
    (ROOT / "inset.json").write_text(json.dumps({"ranking": ranking, "rows": rows}))


if __name__ == "__main__":
    from decimal_confirm import run

    search()
    run(True)
