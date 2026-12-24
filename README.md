# Hippocratic

**Can changing the shape of a letter help a reader catch a clinical detail at a glance?** Hippocratic is an open typeface experiment built on Inter. Try two designs, inspect every machine reading and trace the cases back to their sources.

[**Try the live comparison**](https://mrmps.github.io/hippocratic-research/) · [Physician reports](https://mrmps.github.io/hippocratic-research/physicians/) · [Original 195 comparisons](https://mrmps.github.io/hippocratic-research/library/) · [Download Compact](https://github.com/mrmps/hippocratic-research/releases/download/v0.501/Hippocratic-Compact-0.501.zip) · [Cite this release](CITATION.cff)

![A reconstructed CT coordinate with capital I beside the number 185 in Compact, Inter and Arial](docs/biopsy.png)

An interventional radiology fellow reported reading a CT direction marker as the digit **1**. A biopsy site was almost marked 10 cm away. In this illustration, `I85` reconstructs the coordinate from the account. The [FDA report](https://api.fda.gov/device/event.json?search=mdr_report_key:5292436) describes the confusion, without identifying the typeface. The image above is a new rendering.

> **Research preview.** The reported gains are in machine transcription. We have no evidence yet that clinicians read faster, make fewer errors or achieve better patient outcomes with these fonts. Do not use these examples as clinical instructions.

## Physician reports

A GP read **84% as 94%** on a typed request for care. The [coroner response, concern 2](https://www.judiciary.uk/wp-content/uploads/2025/11/2025-0554-Response-from-Marine-Lake-Medical-Practice.pdf) gives both values. We reconstructed the field below. The typeface and original layout are unknown.

[![Illustrative oxygen saturation field in Compact, Inter and Arial](docs/oxygen.png)](https://mrmps.github.io/hippocratic-research/physicians/#oxygen)

[Browse the physician collection](https://mrmps.github.io/hippocratic-research/physicians/) · [Download the records](public/physicians.json)

| Evidence in the source | Incidents |
|---|---:|
| Both the field and the reading, sometimes translated or normalized | 6 |
| Reconstructed pair or inferred alternative | 7 |
| Misreading without the values or direction | 4 |
| Partial readings, missed fields or assumptions, counted separately | 8 |
| Reference interpretation, counted separately | 3 |

Four of the 17 misreadings are also in the original collection. The 11 related events are separate from that count. The [insulin order](https://mrmps.github.io/hippocratic-research/physicians/#insulin) illustrates a concentration denominator error. The [syringe pump](https://mrmps.github.io/hippocratic-research/physicians/#pump) has no numbers to render. Each entry provides a source and locator. Japanese-only fields use a system font. Mixed-script fields use fallback for unsupported glyphs.

We searched public case series, inquiry records, safety bulletins and cached device reports. We excluded cases where the reader was unspecified, the text was handwritten or the incident involved only interpretation of a medical image. A study can document many errors without describing each event. For example, [this anesthesiology survey](https://pubmed.ncbi.nlm.nih.gov/26768939) reports 274 administration errors and names misreading as a possible contributor. We did not turn the aggregate into individual examples. These additions are outside the frozen machine trials.

## Three readings worth inspecting

### A documented confusion · 6 IU

An [NHS report, chapter 3, case 6](https://www.nicpld.org/courses/fp/learning/assets/DHBuildingSaferNHSPatients.pdf) describes an insulin abbreviation read as 61 units. On the [12px reconstruction](https://mrmps.github.io/hippocratic-research/?q=6%20IU#cases), Tesseract returned `6 IU` for Compact and `61U` for Inter and Arial. Both Qwen models got all three right. Our strict scorer labels `61U` a miss because the alternative `61 U` includes a space.

![Reconstructed 6 IU and raw transcriptions for three fonts](docs/dose.png)

### A win · Kit 52I8

Both Qwen sizes read the capital I as a 1 in Inter and Arial. [Inspect all four sizes](https://mrmps.github.io/hippocratic-research/?q=Kit%2052I8#cases). This is a synthetic identifier.

![The synthetic kit identifier is exact in Compact and misread by both Qwen models in Inter and Arial](docs/kit.png)

### A regression · Batch 34B7

Tesseract returned `Batch 3487` in Compact at 12px. Inter and Arial preserved the B. [Inspect this synthetic example](https://mrmps.github.io/hippocratic-research/?q=Batch%2034B7#cases) or filter the full table to **Inter wins**.

![Batch code with a B read as an 8 in Compact](docs/batch.png)

## What counts as a case?

The [case library](public/library.json) contains **195 comparisons from 149 source URLs**. Multiple rows can come from one source. They are not 195 independent medical incidents. The physician filter returns 16 entries, including two mixed-profession reading exercises. Unknown readers stay unclassified.

| Collection | Pairs | How to interpret it |
|---|---:|---|
| Trial reconstructions | 40 | Linked accounts with a proposed text pair. The original medium is unclear for 26. |
| Earlier comparisons | 54 | Includes reported readings, reconstructions, guidance, product mix-ups and one inferred alternative. |
| Reference only | 101 | Includes 37 handwriting examples, 33 unit interpretations, 18 study examples and 13 other comparisons. |

A [nutrition bag label account](https://api.fda.gov/device/event.json?search=mdr_report_key:1357884) describes a rate of `50.1` read as `501`. In a [meter account](https://api.fda.gov/device/event.json?search=mdr_report_key:624911), the user saw the point in `31.4` and thought it was erroneous. A more visible dot addresses different problems in these two examples. We keep the latter outside the font benchmark.

## Findings

Each candidate faced Inter and Arial on a separate set of 120 synthetic fields, with 30 each for doses, labs, identifiers and medications. These are examples of text, never dosing guidance. Each trial also includes the same [40 reconstructions](public/reconstructions.json) linked to published sources. Their wording and appearance are reconstructed, and many original media are unknown. We kept those development examples outside the primary scores.

| Trial and reader | Hippocratic | Inter | Arial | Gain vs Inter (95% interval, percentage points) |
|---|---:|---:|---:|---:|
| Research · Tesseract | 397/480 | 382/480 | 380/480 | +3.13 (0.00 to 6.46) |
| Research · Qwen family | 238/240 | 234/240 | 237/240 | +1.67 (0.42 to 3.33) |
| Compact · Tesseract | 408/480 | 392/480 | 381/480 | +3.33 (0.63 to 6.46) |
| Compact · Qwen family | 239/240 | 235/240 | 236/240 | +1.67 (0.00 to 3.75) |

Neither trial reached the target of at least five points with a positive lower bound in both families. Inter's Qwen scores were already above 97%. We resampled whole fields 10,000 times, retaining paired readings across sizes and models. The intervals describe this synthetic sample. Similar templates and shared model training limit generalization.

Research increases the length of the arms on I, extends the flag of 1, enlarges the decimal point and adds tracking. We screened 345 designs. Its Tesseract readings included 28 exact substitutions into the predefined alternative against Inter's 23, all on identifiers. Three additional placements exceeded their allocated boxes.

Compact used the first synthetic panel for development. We screened 178 designs with tighter spacing, adjusted B and 8, and gave each exact substitution four extra error points. On its own fresh panel, Compact recorded 30 such Tesseract substitutions against Inter's 31, and zero on Qwen against four. It fit all 582 previously valid scene placements. One excluded EHR placement still clips. Different panels prevent ranking the two candidates directly. Design constraints and visual inspection do not substitute for a professional type review.

[Research results](public/summary.json) · [Compact results](public/compact/summary.json) · [Placement checks](public/compact/fit.json)

At 10px the exploratory Qwen check on Compact yielded 236/240 against 235/240 for Inter, a gain of 0.42 points (95% interval −1.67 to 2.92). The small difference is consistent with no gain.

![Regular and bold Compact specimens, including ambiguous characters and clinical text](public/compact/specimen.png)

## Inspect the study

Run `npm ci` and `npm run dev`. Open [Compact](http://127.0.0.1:3421/) or [Research](http://127.0.0.1:3421/original/). Use `npm run build` for a standalone export in `out/` hosted at the root of a domain. The comparison uses the bundled fonts. The live Arial column uses locally available fonts. Pre-rendered Arial crops use macOS Arial. No Arial font files are distributed.

Each results.json contains reader outputs, ground truth, alternatives and paths relative to its own trial directory. Scoring strips outer whitespace then requires an exact match. Blanks count as errors. The inputs are isolated crops, not full scenes. Tesseract 5.5.3 uses English single-line mode at 16, 12, 11 bold and 10 pixels with increasing blur. Qwen3.5 0.8B and 2B use 12px crops resized to fit a 256 × 64 canvas. The extra Compact 10px readings are exploratory, collected after the primary analysis and excluded from it.

## Verify or replay

Use Python 3.12, Pillow 13.0.0, NumPy 2.5.5 and fontTools 4.69.1 with Brotli. The audit verifies the frozen panel, model output coverage, image hashes and zipped webfonts, then rebuilds both summaries. For browser checks install Playwright with Chromium and WebKit, then run the last command with the local server running.

```sh
python benchmark/audit.py
TRIAL=compact python benchmark/audit.py
python benchmark/check_site.py
python benchmark/check_physicians.py http://127.0.0.1:3421
python benchmark/figures.py http://127.0.0.1:3421
```

To rerun the readers, use a scratch checkout on Apple Silicon with macOS Arial, libtesseract, English trained data and mlx-vlm 0.8.6. Cache the two MLX snapshots at the revisions in benchmark/evaluate.py. Model outputs may vary by environment. The search pipeline and original scene library are outside this distribution.

```sh
export OMP_THREAD_LIMIT=1
for TRIAL in original compact; do
  export TRIAL
  python benchmark/evaluate.py render
  for model in small large; do
    python benchmark/evaluate.py "$model"
    if [ "$TRIAL" = compact ]; then STRESS=1 python benchmark/evaluate.py "$model"; fi
  done
  python benchmark/evaluate.py pack
  python benchmark/audit.py
done
```

## Data and sources

- [Compact panel](public/compact/panel.json) · [raw outputs](public/compact/results.json) · [input images](public/compact/inputs) · [original panel](public/panel.json) · [original outputs](public/results.json)
- [Inter](https://github.com/rsms/inter) supplies the base outlines. [Tesseract](https://github.com/tesseract-ocr/tesseract), [Qwen 0.8B](https://huggingface.co/mlx-community/Qwen3.5-0.8B-4bit) and [Qwen 2B](https://huggingface.co/mlx-community/Qwen3.5-2B-4bit) supply the readers. [Exact revisions, rendering and prompt](benchmark/evaluate.py) · [scoring and bootstrap](benchmark/audit.py)
- Each source-linked comparison records the setting, role, text, alternative, evidence note and source URL. The case collection was curated from public reports and studies. It is a convenience sample, unsuitable for estimates of error prevalence or causal attribution.

## Use and feedback

[Compact 0.501 archive](public/compact/HippocraticResearch.zip) · [Original 0.500 archive](public/HippocraticResearch.zip) · [SIL OFL 1.1](public/OFL.txt)

Each archive includes static regular and bold TTF and WOFF2 fonts for Latin text. Install the TTF files for desktop evaluation or self-host WOFF2 for web experiments. Check glyph coverage, clipping, fallback and print output before relying on a layout. Keep the included SIL Open Font License with redistributed fonts. Project code uses the [MIT license](LICENSE). Arene theme terms are in [app/arene/LICENSE](app/arene/LICENSE).

For reproducible reports include the trial, browser, operating system, size and a fictional example. Never submit patient data or screenshots of patient records.
