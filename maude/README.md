# Clinical type specimens

[Try the live explorer](https://ember-globe-de88.here.now/) · [Reviewed examples](curated.json) · [All measured cases](results.json) · [Clinical collection](../tests/SOURCES.md)

A nurse reportedly read a pump's [fractional concentration as a whole number](https://api.fda.gov/device/event.json?search=mdr_report_key:1544104). At 14 px, Gaussian blur 0.55 px and a binary ink cutoff of 144/255, these are the enlarged pixels for `.1` in Regular.

| Liberation Sans | Hippocratic |
| --- | --- |
| <img src="control.png" width="126" alt="A 1 with no surviving point"> | <img src="candidate.png" width="126" alt="A point and a 1"> |

This is a controlled reproduction of one failure mode. The source does not identify the original raster. The examples include unsafe notation. Do not use them as medical instructions.

## Repeat the experiment

From the repo root, install the main requirements and Playwright Chromium. Use Python 3.12.

```sh
python maude/evaluate.py
python maude/preview.py
python maude/climb.py
python maude/evaluate.py --fonts dist/search --out dist/search/assessment.json
```

The evaluator checks two weights, seven sizes, three blur radii and three thresholds. A strip index equals size index × 9 + blur index × 3 + threshold index. A blank label or identical pair fails. For a single missing decimal, the control uses an empty outline with unchanged advance, so a spacing shift alone cannot pass. Truncation probes compare the first 72 px. A changed advance or newly failed condition exits nonzero. A difference of one pixel can pass. These correlated measurements do not establish readability, error rates or clinical efficacy.

The search changes only period height and capital I bars. It rejects new synthetic failures, additional neighbor fusions, lost control conditions and advance changes. It checks the selected profiles against the reviewed cases separately. Repeated evaluation on known cases is not a blinded study. Outputs under dist/search are experimental artifacts. No font is installed or promoted.

## Reproduce the data pipeline

Use a private working directory outside this repository. Install ijson==3.6.0 for ingestion and use a current curl on macOS or Linux. The [openFDA manifest](https://api.fda.gov/download.json) changes over time. Preserve the run's download.json, manifest, source hashes and inference receipts. A full run requires substantial disk space and paid inference. Set CLASSIFY_API_KEY in your environment.

```sh
repo="$PWD"
work="$(mktemp -d)"
(cd "$work" && python "$repo/maude/ingest.py")
python maude/classify.py "$work" --workers 5
python maude/classify.py "$work" --audit
python maude/compile_hits.py "$work"
python maude/evaluate.py --cases "$work/compiled/cases.json" --out "$work/compiled/results.json"
python maude/climb.py --probes "$work/compiled/candidates.json"
```

Ingestion extracts nonempty narrative blocks. One report may have multiple blocks, multiple reports can concern one event and some have no text. Long narratives are split with overlap. The compiler retains source keys and groups equivalent synthetic probes. It separates possible candidates, unsupported hits and likely false positives. Mapping a report to a stress test does not verify the cause or identify the exact characters. False negatives are possible. Verify the narrative, source and comparison values before adding anything to curated.json. Keep illustrative values labeled. Only the reviewed list and clinical collection feed the public explorer.

Font licenses travel with the files. The repository software license does not grant rights to third-party incident narratives. No bulk narratives are bundled.
