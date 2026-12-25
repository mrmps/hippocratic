# Clinical type specimens

[Try the live explorer](https://ember-globe-de88.here.now/) · [Reviewed examples](curated.json) · [All measured cases](results.json) · [Clinical collection](../tests/SOURCES.md)

A nurse reportedly read a pump's [fractional concentration as a whole number](https://api.fda.gov/device/event.json?search=mdr_report_key:1544104). At 14 px, Gaussian blur 0.55 px and a binary ink cutoff of 144/255, these are the enlarged pixels for `.1` in Regular.

| Liberation Sans | Hippocratic |
| --- | --- |
| <img src="control.png" width="126" alt="A 1 with no surviving point"> | <img src="candidate.png" width="126" alt="A point and a 1"> |

This is a controlled reproduction of one failure mode. The source does not identify the original raster. The examples include unsafe notation. Do not use them as medical instructions.

## December 18, 2026 archive

[Coverage receipt](coverage.json) · [Synthetic fixtures](probes.json) · [Search results](search.json)

All 380 openFDA partitions reconciled. Of 27,115,485 reports, 505,028 had no usable text. The other reports yielded 61,353,172 nonempty blocks. Overlapping chunks produced 153,636 hosted Jev decisions and 61,293,059 Laya decisions in the Context workspace. The second route uses the classifier.dev checkpoint with a separate ranking model. The hosted API did not process the entire archive.

The pipeline flagged 497,210 report IDs for review. Many concern damaged screens or have insufficient evidence. The narrower candidate group comprises 15,114 flags across 13,242 reports. A model prediction cannot establish an actual typography failure. The 153 grouped probes use 97 distinct pairs, with repeat pairs across failure mechanisms and evidence categories. Of these probes, 125 are candidates and 28 are diagnostic controls. The search uses unique candidate inputs after removing reviewed pairs. No raw narratives, learned vocabulary or unreviewed report associations are published.

Run `python maude/evaluate.py --cases maude/probes.json --out artifacts/probes.json` to replay all 19,278 synthetic rendering checks. Run `python maude/climb.py --probes maude/probes.json` to replay the 30-profile search. The retained configuration matched version 0.102 in both weights. The archive workflow is optional for reproducing the font evaluation.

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

## Additional coverage and fallback

Run `python maude/recall.py "$work" --workers 6` before compilation to include the independent text search. The compiler adds a probe for a matching category that the model did not flag on that same narrative row. It keeps an internal ledger with row locators and supplemental matches. The results count tests and flags, not distinct injuries.

After the hosted Jev run exhausted available provider credits, the fallback used the open Laya checkpoint from the classifier.dev implementation on Context Modal. These are different routes and models. To resume from an existing set of Jev receipts, install scikit-learn 1.7.2 alongside NumPy 2.5.5 for training. Use the Modal CLI with an authenticated Context profile and the same working directory.

```sh
python maude/train_rank.py "$work"
MODAL_PROFILE=context modal run maude/laya_batch.py --root "$work" --seconds 8400
python maude/classify.py "$work" --audit
```

The fallback downloads the same FDA partitions to the compute environment, verifies archive and text hashes against the local snapshot and skips saved batches. It needs up to 20 H100 workers. The time argument limits scheduling and is not a billing guarantee. Preserve rank.json privately with the original receipts. The linear ranker learned from Jev outputs, not expert labels. It suppresses weak model hits unless supported by visual keywords. Every raw positive index, class and ranking margin is retained for reprocessing. Confidence is not comparable between models. Audit counts each model's decisions separately. A complete audit establishes processing coverage only.

The optimizer restricts the ratio of period height to width to 0.90–1.13. This design choice keeps a larger mark compact. It prevents the pixel survival objective from pushing the shape toward a vertical bar.

## Audit the complete export

Run `python maude/screen.py "$work"` after training to apply the same lexical model independently to every nonempty narrative, including blocks Laya did not flag. This CPU pass does not count toward GPU or hosted inference coverage. The compiler also considers nonnegative lexical margins with visual evidence on rows that would otherwise be missed. Neither a margin nor a pattern match is confirmation.

Run the text search, compiler and evaluation again after inference stops. Write evaluation results to `$work/compiled/all-results.json` and then run `python maude/report.py "$work"`. The report checks the archive inventory, input hashes, row counts, result counts and whether every flagged report has at least one probe. The inference completion field is independent of the archive counts. Estimated USD in inference receipts covers only provider responses that returned a price. Modal compute is separate.
