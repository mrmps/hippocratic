"""Focus alternates limited to one fractional digit, including multi-digit integers."""

import io
import re
from copy import deepcopy

import shared_climb
from fontTools.ttLib import TTFont

simulator = shared_climb.simulator


def encode(text, p):
    return re.sub(r"1\.(?=[0-9](?![0-9]))", "\ue001\ue002", text)


def build(p, w=400):
    font = TTFont(io.BytesIO(shared_climb.build(p, w)), recalcTimestamp=False)
    lookup = font["GSUB"].table.LookupList.Lookup[-1]
    (original,) = lookup.SubTable
    assert (
        lookup.LookupType == 6
        and original.Format == 3
        and original.LookAheadGlyphCount == 1
    )
    # First matching subtable wins. Consume the original input without
    # substituting when two digits follow the period.
    ignore = deepcopy(original)
    ignore.LookAheadCoverage.append(deepcopy(ignore.LookAheadCoverage[0]))
    ignore.LookAheadGlyphCount = 2
    ignore.SubstLookupRecord = []
    ignore.SubstCount = 0
    lookup.SubTable.insert(0, ignore)
    lookup.SubTableCount = len(lookup.SubTable)
    for rec in font["name"].names:
        if rec.nameID in (1, 3, 4, 6):
            rec.string = (
                rec.toUnicode().replace("Focus", "Precision").encode(rec.getEncoding())
            )
    out = io.BytesIO()
    font.save(out)
    return out.getvalue()
