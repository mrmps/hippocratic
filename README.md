# Hippocratic

**Can changing the shape of a letter help a reader catch a clinical detail at a glance?** Hippocratic is an open typeface experiment built on Inter. Compare eleven fonts, inspect every machine reading and trace the cases back to their sources.

[**See every change from Inter and 639 hard cases**](https://mrmps.github.io/hippocratic-research/Hippocratic-vs-Inter.html) · [**Try the live comparison**](https://mrmps.github.io/hippocratic-research/) · [Decimal study](https://mrmps.github.io/hippocratic-research/decimals/) · [Clinical cases](https://mrmps.github.io/hippocratic-research/readings/) · [Physician reports](https://mrmps.github.io/hippocratic-research/physicians/) · [Original 195 comparisons](https://mrmps.github.io/hippocratic-research/library/) · [Download Compact](https://github.com/mrmps/hippocratic-research/releases/download/v0.501/Hippocratic-Compact-0.501.zip) · [Cite this release](CITATION.cff)

![A reconstructed CT coordinate with capital I beside the number 185 in Compact, Inter and Arial](docs/biopsy.png)

An interventional radiology fellow reported reading a CT direction marker as the digit **1**. A biopsy site was almost marked 10 cm away. In this illustration, `I85` reconstructs the coordinate from the account. The [FDA report](https://api.fda.gov/device/event.json?search=mdr_report_key:5292436) describes the confusion, without identifying the typeface. The image above is a new rendering.

> **Research preview.** The reported gains are in machine transcription. We have no evidence yet that clinicians read faster, make fewer errors or achieve better patient outcomes with these fonts. Do not use these examples as clinical instructions.

## One comparison, two matched panels

[**Compare the eleven fonts**](https://mrmps.github.io/hippocratic-research/) · [Paired scores](public/paired.csv) · [Every loss against Compact](public/regressions.csv) · [Numeric checks](public/numeric-audit.csv) · [All crops and transcripts](public/shared.json)

Every font faces the same 4,096 distinct strings across a [development panel](benchmark/shared_panel.json) and a [confirmation panel](benchmark/shared_hold.json), sampled from six groups of numeric clinical writing. The table starts with 21 previously reported fields at two sizes, excluded from the fresh scores. The surrounding devices, charts and labels illustrate the setting. Both readers saw only the isolated field. Choose **Outcome** then **Losses vs Compact** to inspect newly missed readings. All examples share one continuous scroll. The browser loads a single bundle of field crops and draws only nearby rows.

![Hippocratic comparison with reconstructed meter, isolated crops and both readers](docs/comparison.png)

### Confirmation results

**Keep Compact as the reference.** Decimal scored highest but lost 152 readings that Compact got right. Focus recovered 18 and lost six, including `1.44 mL/h` read as `1.44 mL/min`. Precision recorded two gains and one loss, all in spacing or capitalization. Lead corrected two spaces but lost two numeric readings. The models returned `1,67 mmol/L` for `1.67 mmol/L` and `l76` for `1.76`. No challenger cleared the zero-loss requirement.

Each model read 2,048 fields. The combined percentage counts 4,096 answers. The last column counts outputs matching the proposed confusion, including errors shared with Compact.

| Font | 0.8B exact | 2B exact | Combined | Gains | Losses | Listed alternative |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Compact | 1658 | 1754 | 3,412 (83.30%) | 0 | 0 | 29 |
| Decimal | 1688 | 1759 | 3,447 (84.16%) | 187 | 152 | 10 |
| Inter | 1629 | 1695 | 3,324 (81.15%) | 105 | 193 | 64 |
| Arial | 1562 | 1572 | 3,134 (76.51%) | 140 | 418 | 120 |
| Focus | 1664 | 1760 | 3,424 (83.59%) | 18 | 6 | 27 |
| Precision | 1659 | 1754 | 3,413 (83.33%) | 2 | 1 | 29 |
| Lead | 1657 | 1755 | 3,412 (83.30%) | 2 | 2 | 29 |
| Pair | 1666 | 1763 | 3,429 (83.72%) | 47 | 30 | 24 |
| Inset | 1658 | 1758 | 3,416 (83.40%) | 15 | 11 | 28 |
| Research | 1649 | 1786 | 3,435 (83.86%) | 140 | 117 | 46 |
| Contour S3 | 1685 | 1755 | 3,440 (83.98%) | 130 | 102 | 26 |

**Almost all separation came from severe blur at small sizes.** Each row below has 1,024 answers per font. At 12px every font was perfect on these synthetic strings. On the separate 21 reported examples at two sizes, Compact scored 58/84, Decimal 61/84, Inter 56/84 and Arial 53/84. Pair gained two with zero losses there but lost 30 on confirmation.

| Size | Compact | Decimal | Focus | Precision | Lead | Inter | Arial |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 7px | 457 | 473 | 463 | 457 | 457 | 371 | 260 |
| 8px | 910 | 928 | 916 | 911 | 910 | 909 | 835 |
| 10px | 1021 | 1022 | 1021 | 1021 | 1021 | 1020 | 1015 |
| 12px | 1024 | 1024 | 1024 | 1024 | 1024 | 1024 | 1024 |

Across all 91,036 font and reader comparisons, we replayed all 2,236 losses against Compact. 2,156 recurred. The primary results retain the rest. Precision's three gains and zero losses on the first panel were all restored spaces before `mL/h`. On four extra offsets of those affected first-panel fields, Precision lost nine reads, including `31.1` becoming `311`.
On the extra confirmation offsets, Precision gained 7 exact reads and lost 7 across 984 affected readings.
On the extra confirmation offsets, Lead gained 10 exact reads and lost 12 across 2,112 affected readings.

### How to interpret a win

Each field has one preassigned size, blur, offset and noise seed, shared across fonts. Each panel has 512 fields at each of 7, 8, 10 and 12 pixels. The two smallest sizes deliberately stress the models. Changing advances changes the raster width and can also change the noise realization. We oversampled decimal strings including `1.`. The leading-dot strings are intentional stress examples. This distribution is artificial. It cannot estimate the frequency of errors in practice.

Each cell contributes one exact transcription per reader after trimming outer whitespace. A gain is a correct answer where Compact was wrong. A loss is a miss where Compact was correct. Errors in case or spacing count, as do blanks and unrelated answers. We include every loss and flag accidental matches to a listed alternative separately. Equal pixels reuse one prediction. We rerendered and hashed every crop, then repeated both sides of each loss in reverse input order with batches of 48 instead of 96. Replay never overrides a primary result. The CSV escapes spreadsheet formula prefixes with a leading apostrophe. JSON preserves raw responses.

**A hidden regression.** Find `1.1 g` at 7px on confirmation (seed 2000774). Qwen 2B returned `1.1` in Compact, `1.7` in Precision and Lead, and `1.3g` in Decimal. All four failed exact match. Only Compact kept the number. Each result repeated.

The numeric audit also examines the leading signed number, including decimal punctuation, while ignoring the rest of the line. It covers all numeric regressions, even when the baseline already missed the unit, plus the Precision and Lead interventions and four additional offsets of each affected field. Phase zero is the primary comparison. Later phases vary both subpixel position and noise and count as sensitivity checks only. The numeric check does not assess whether the unit, context or clinical interpretation is correct.

### Candidate selection

We used 12 processes to search 1,166 fixed-width designs. Tesseract screened 34,980 development views and 5,000 additional checks. Each Tesseract miss cost one point, plus three for losing a correct baseline read and four for missing at 10px regular or 11px bold. Dropping the period cost four more. The search added 0.025 times the sum of squared parameter changes normalized by their axis maxima. This discourages large outline changes. We did not run a blinded aesthetic study.

We compared seven finalists with Compact using two Qwen3.5 readers, expanded to 96 parameter vectors through mutation, crossover and small changes near the original, and fixed two designs using only older development strings. The development loss first favors gaining at least one read on each model, then minimizes new losses and newly dropped dots. Remaining ties favor more gains and smaller parameter changes. Neither of the two new panels informed those choices. [Development scores and parameters](public/shared.json) accompany the results.

On a 2,048-unit em, [Focus](public/focus/400.ttf) moves the stem of the 1 left 32 units and the following period right and up by 32 units before a fractional digit. [Precision](public/focus/precision-400.ttf) uses the same design space, scored only on fields with a single fractional digit, and restricts substitution to those contexts. OpenType contextual alternates must be enabled. The BASIC benchmark applies the substitution explicitly. Native kerning, shaping and fallback vary by application. Only regular weight was measured on this panel. The extra weights are development artifacts.

We used the BF16 checkpoints of Qwen3.5 0.8B and 2B with deterministic decoding, isolated input crops and the same transcription prompt for every font. Both belong to one model family. Previous panels below used 4-bit MLX checkpoints. Compare within each experiment. No accuracy here is a human outcome.

### Replay the shared study

For a CPU-only check run `python benchmark/shared_report.py` from the project root with Pillow installed. It checks the released crops against their hashes, matches all loss records to the transcripts and regenerates the score table. To regenerate inference use the local macOS rendering prerequisites below plus a configured Modal environment for the pinned checkpoints. This uses paid GPU compute, up to eight H100 workers per model. Run in a clean checkout. Use a Pillow build without libraqm, local Tesseract with English data, Arial and the Modal CLI. The first three Python commands prepare local files.

```sh
export TRIAL=compact OMP_THREAD_LIMIT=1
python benchmark/shared_run.py render
python benchmark/shared_climb.py
python benchmark/shared_select.py start
modal run benchmark/shared_modal.py::prepare
modal run benchmark/shared_modal.py::run
modal run benchmark/shared_modal.py::run --source additional
python benchmark/shared_select.py mutate
modal run benchmark/shared_modal.py::finish --python "$(command -v python)"
python benchmark/shared_learn.py render
modal run benchmark/shared_modal.py::confirm --python "$(command -v python)"
python benchmark/shared_report.py
```

## Why Arial read 1.8 more often

[Inspect the decimal study](https://mrmps.github.io/hippocratic-research/decimals/) · [Crops](public/decimal/) · [Model outputs and search rankings](public/decimals.json)

The [meter report](https://mrmps.github.io/hippocratic-research/readings/#alert) describes an obstructed display. Our stress test isolates a different question. Does a tiny, blurred decimal stay distinct from the preceding digit?

At 64 pixels per em, the blank gap from the right edge of the 1 to the period was 17 pixels in Arial and 10 in Compact. Compact already had the larger period. We moved only the 1 by seven source pixels (0.77 pixels at 7px), keeping the period and 8 in place. Each comparison used the same 48 offsets, noise samples and canvas dimensions. Exact reads of `1.8` changed in both directions.

| 7px crop | Qwen3.5 0.8B | Qwen3.5 2B |
|---|---:|---:|
| Compact | 6/48 | 28/48 |
| Compact with wider gap | 33/48 | 45/48 |
| Arial | 38/48 | 38/48 |
| Arial with narrower gap | 24/48 | 18/48 |

Spacing explains part of Arial’s advantage under these conditions. The raw data separates this fixed-canvas test (`fixed`) from changing the advance alone (`gap`), which also changed the raster width. The altered Arial specimens are experimental images only.

### What changed in the font

![1.8 in Decimal, Pair, Inset, Compact, Inter and Arial at 80px in Chromium](docs/decimal.png)

**Decimal** adds a foot to the 1 and widens the advances of the 1 and period. Across [48 withheld synthetic fields](benchmark/decimal_holdout.json) at 12, 8 and 7px, it scored 126/144 and 130/144 on the two readers. Against Compact it gained 20 exact transcriptions and lost seven. Both models lost `158` at 7px. Unit capitalization and missing spaces counted as errors.

**Pair** uses that footed alternate only before a period. It also affects sentence endings. The fresh panels use regular weight only. The OpenType feature `calt` must be active. Our BASIC rasterizer applies the substitution explicitly using an internal temporary glyph mapping. It reuses Compact outputs where the glyph sequence is unchanged. The unchanged 36 fields on each contextual design’s fresh panel therefore equal Compact by construction. Application kerning, hinting and shaping can differ.

On the [second panel](benchmark/decimal_confirmation.json), Pair got 257/288 exact, Compact 256, Inter 237 and Arial 225. Pair gained five and lost four versus Compact, including `1.95 kg` transcribed as `1.85 kg`. On the 21 prior fields Pair gained one exact read with zero losses versus Compact. That result did not carry over to fresh fields.

**Inset** moves the stem toward the tip of the flag by 112 units on a 2048-unit em without changing the advance. It uses the same contextual trigger as Pair. Both models scored seven stem positions on 18 development crops each, including errors from the second panel. The lowest combined error count with two extra points per dot deletion determined the design for the [third panel](benchmark/decimal_validation.json).

Inset scored 264/288, one below Compact. It changed `1.79` to `1.29` and `21.9` to `25.9` on individual 7px views. On just the 12 affected strings, Inset got 64/72 versus Compact 65, Inter 65 and Arial 62. On Pair’s affected strings, Pair got 62/72 versus Compact 61, Inter 63 and Arial 59.

| Synthetic panel | Design | Compact | Inter | Arial | Gains / losses vs Compact |
|---|---:|---:|---:|---:|---:|
| First, Decimal | 256 | 243 | 228 | 205 | 20 / 7 |
| Second, Pair | 257 | 256 | 237 | 225 | 5 / 4 |
| Third, Inset | 264 | 265 | 250 | 213 | 1 / 2 |

Each row uses a different set of 48 strings, with 288 reads per font. Compare within rows. Every font got every 12px field correct. On the same 32 new renderings of `1.8` at 7px, Pair got 54/64 exact, Decimal 52, Arial and Inset 43, Inter 32 and Compact 18. **Keep Compact as the research release.** All three experimental designs lost some previously correct readings.

We count exact text after trimming outer whitespace. Each of the last two sets deliberately includes 12 strings containing `1.`. No set estimates frequency in practice. Repeats use 32 new offsets each for three familiar strings. The 21 earlier incident fields include development examples. The larger and smaller readers share a model family. These are correlated measurements and isolated machine transcriptions.

### Reproduce the decimal study

Use the Apple Silicon setup below with Pillow BASIC (no RAQM). The proxy search used 12 parallel workers, 793 parameter vectors and 30 Tesseract readings per vector. The proxy penalizes each error, adds one for empty output and three for losing the dot, then adds 0.15 times the sum of squared parameter changes. The first Qwen round compared 25 designs including controls. The second compared ten, counting a 12px error as five points, a stress error as one and adding two each for a missing dot and for a new miss relative to Compact. Ties favor lower worst-reader loss and then smaller parameter changes. A hash check and a saved selection guard the first holdout. Pair was designed after reviewing those errors, so only the second set was new for Pair.

```sh
export TRIAL=compact HF_HUB_OFFLINE=1 OMP_THREAD_LIMIT=1
python benchmark/decimal_geometry.py
python benchmark/decimal_ablation.py
python benchmark/decimal_fixed.py
python benchmark/decimal_search.py search
python benchmark/decimal_search.py refine
python benchmark/decimal_final.py
python benchmark/decimal_confirm.py
python benchmark/decimal_inset.py
# With npm run dev running in another terminal
python benchmark/check_decimals.py http://127.0.0.1:3421
```

## What clinicians read

A printed infusion order split `0.1mL/h` after the `m`. A nurse read the **L** at the start of the next line as **1**. [PMDA case 142](https://www.pmda.go.jp/files/000271649.pdf) describes the break. The reconstruction below preserves it. Keeping a number and its unit together is a layout intervention worth testing alongside letter shapes.

[![An infusion order broken across two lines in Hippocratic Compact, Inter and Arial](docs/line-break.png)](https://mrmps.github.io/hippocratic-research/readings/#line-break)

[Compare all 117 pairs](https://mrmps.github.io/hippocratic-research/readings/) · [Download the source-linked data](public/readings.json)

| Evidence | Pairs | What the comparison shows |
|---|---:|---|
| Reported pair | 28 | Both readings on a documented label, printed form or digital display. Formatting can be normalized. |
| Reported values | 11 | Quantities, interpretations or entries where the precise display or reading is uncertain. |
| Format uncertain | 78 | Records including prescription and fax errors. Some originals may be handwritten. The second field can be the product selected after a documented misreading. |

The first group covers **27 incidents**, with 19 pairs new to this site. One [glucose meter incident](https://ismpcanada.ca/wp-content/uploads/ISMPCSB2003-04Insulin.pdf) involved both `1.8` read as `18` and `LO` read as `10`. Across all three groups, 99 comparisons are new and 18 revisit earlier examples. Use the `incident` field to group readings within an event. Use `category` to separate the evidence levels. A dispensing role does not establish a professional credential.

Three more cases illustrate different limits of a font change.

* A nurse checking a pump from a corridor saw `41` and assumed the decimal in `4.1` was there. [JCQHC report 61, page 54](https://www.med-safe.jp/pdf/report_2020_1_T002.pdf)
* A pharmacist checked a Tegretol box before glancing at a `TRENTAL` label. The strengths matched. [New Zealand HDC, paragraphs 11–19](https://www.hdc.org.nz/decisions/search-decisions/2020/18hdc01943/)
* A radiopharmacy technologist read `0.915 mCi` as `9.15 μCi`. A second technologist then misread the dose label. The report does not specify how that label was produced. [NRC, Pharmacy Errors](https://www.nrc.gov/docs/ML0620/ML062060013.pdf)

We screened incident reports, regulator decisions, journal articles, Japanese safety bulletins and cached FDA device narratives. Search results and duplicate accounts do not count as cases. The collection has no population denominator. The renderings illustrate the reported field in a simulated setting. Japanese examples use a system font. Unsupported characters can fall back individually, including Greek μ in the bundled Inter subset. None of these additions changed the frozen trials.

## Can the models reproduce a reported error?

**Two of 21 comparable reported pairs reproduced under severe synthetic blur.** On four standard views (10–16 px), both Qwen readers transcribed all 84 fields per face correctly. We added 8 px and 7 px after seeing that ceiling. These results describe the reconstructed fields only. The models share a family, and a match cannot establish why a person made the mistake.

[![Glucose meter reconstruction and isolated reads showing 1.8 mistaken for 18](docs/meter.png)](https://mrmps.github.io/hippocratic-research/readings/#alert)

| Exact reads at 7–8 px | Compact | Contour S3 | Inter | Arial |
|---|---:|---:|---:|---:|
| All 21 fields · Qwen 0.8B | 30/42 | 31/42 | 29/42 | 28/42 |
| All 21 fields · Qwen 2B | 33/42 | 34/42 | 33/42 | 35/42 |
| Nine held-out fields · Qwen 0.8B | 14/18 | 13/18 | 13/18 | 10/18 |
| Nine held-out fields · Qwen 2B | 14/18 | 14/18 | 14/18 | 14/18 |

[Inspect every reading](https://mrmps.github.io/hippocratic-research/readings/) · [Raw output](public/reads.json) · [Repeat runs](public/repeats.json) · [Candidate selection](public/selection.json)

**Keep Compact as the research release.** We held nine fields from separate incidents out of glyph selection. Contour S3 gained one exact reading over Compact on those fields and lost two. On the 7 px view, Qwen 0.8B recovered `6 mg/hr` but changed `60mg` to `80mg` and changed the case of the unit in `50 MG/HR`. These are small exploratory comparisons. No clinician study or aesthetic preference test was performed.

### Which errors came back?

For each case and size where a model returned the full documented alternative, we generated 12 more crops per face with fresh noise and subpixel offsets. Counts below are **exact reproductions of the reported error**, so lower is better. Other wrong strings still count against transcription accuracy.

| Field and reading | Reader | Compact | Contour S3 | Inter | Arial |
|---|---|---:|---:|---:|---:|
| [Pump .1 as 1](https://api.fda.gov/device/event.json?search=mdr_report_key:1544104) · 8 px | 0.8B | 0 | 0 | 2 | 7 |
| Same field | 2B | 0 | 0 | 0 | 0 |
| [Meter 1.8 as 18](https://ismpcanada.ca/wp-content/uploads/ISMPCSB2003-04Insulin.pdf) · 7 px | 0.8B | 4 | 4 | 11 | 1 |
| Same field | 2B | 1 | 0 | 0 | 0 |
| [Fax 0.6 mg as 0.8 mg](https://www.pharmacytimes.com/view/be-wary-of-the-wrong-dosing-unit-being-used-in-directions) · 7 px, format uncertain | 0.8B | 0 | 1 | 4 | 5 |
| Same field | 2B | 0 | 0 | 2 | 3 |

The fax is outside the primary panel. The meter result illustrates the difference between avoiding one substitution and reading correctly. On the 12 repeats with Qwen 0.8B, Arial got 10 exact, Contour 2, and Compact and Inter 1 each. Neither the original pop-up nor the fax defects were recreated.

### How the search worked

The machine input is one isolated field per image, without a prompt containing its answer. Each of 117 fields was tested at six sizes with both readers. Of these, 46 shared a comparison across all four faces, including 25 with weaker evidence. The other 71 used a single Hiragino Sans rendering because of script coverage. They are excluded from all head-to-head scores. Exact scoring preserves case, punctuation and internal spaces. Blank, unrelated and malformed output count as misses. Image hashes allow identical inputs to share a prediction. The illustrated scenes and the isolated crops have different layouts.

Two parallel searches evaluated 625 and 645 parameter vectors including controls, some with identical outlines. We varied digit counters, strokes, the decimal point, letter shapes and related features at fixed advances. The 86,760 Tesseract reads screened designs on 12 development fields. The search penalized large deformations and rechecked finalists at other offsets. Fourteen finalists went to both Qwen models. Selection minimized four points per standard error, one per stress error and three extra per reproduced substitution. Ties favored lower worst-reader loss, then smaller squared parameter changes. [Contour S3](public/contour/) is experimental. It does not replace the released font.

To replay with the same local MLX environment described below, macOS Hiragino Sans W3/W6 and the pinned Compact assets, run from the repository root. Preserve the case order for the random seeds. The initial and stress searches use separate process pools. Run the last step after both finish.

```sh
export OMP_THREAD_LIMIT=1
python benchmark/climb.py
python benchmark/climb.py --stress
TRIAL=compact python benchmark/incident.py
python benchmark/audit.py
```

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

An [NHS report, chapter 3, case 6](https://www.nicpld.org/courses/fp/learning/assets/DHBuildingSaferNHSPatients.pdf) describes an insulin abbreviation read as 61 units. On the [12px reconstruction](https://mrmps.github.io/hippocratic-research/compact-study/?q=6%20IU#cases), Tesseract returned `6 IU` for Compact and `61U` for Inter and Arial. Both Qwen models got all three right. Our strict scorer labels `61U` a miss because the alternative `61 U` includes a space.

![Reconstructed 6 IU and raw transcriptions for three fonts](docs/dose.png)

### A win · Kit 52I8

Both Qwen sizes read the capital I as a 1 in Inter and Arial. [Inspect all four sizes](https://mrmps.github.io/hippocratic-research/compact-study/?q=Kit%2052I8#cases). This is a synthetic identifier.

![The synthetic kit identifier is exact in Compact and misread by both Qwen models in Inter and Arial](docs/kit.png)

### A regression · Batch 34B7

Tesseract returned `Batch 3487` in Compact at 12px. Inter and Arial preserved the B. [Inspect this synthetic example](https://mrmps.github.io/hippocratic-research/compact-study/?q=Batch%2034B7#cases) or filter the full table to **Inter wins**.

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

Compact used the first synthetic panel for development. We screened 178 designs with tighter spacing, adjusted B and 8, and gave each exact substitution four extra error points. On its own fresh panel, Compact recorded 30 such Tesseract substitutions against Inter's 31, and zero on Qwen against four. It fit all 582 previously valid scene placements. One excluded EHR placement still clips. These earlier panels cannot rank the two candidates directly. The shared comparison above uses matched inputs. Design constraints and visual inspection do not substitute for a professional type review.

[Research results](public/summary.json) · [Compact results](public/compact/summary.json) · [Placement checks](public/compact/fit.json)

At 10px the exploratory Qwen check on Compact yielded 236/240 against 235/240 for Inter, a gain of 0.42 points (95% interval −1.67 to 2.92). The small difference is consistent with no gain.

![Regular and bold Compact specimens, including ambiguous characters and clinical text](public/compact/specimen.png)

## Inspect the study

Run `python benchmark/atlas.py` with the benchmark dependencies to regenerate the [standalone comparison](public/Hippocratic-vs-Inter.html). The 639 views include all 42 reported views and the 597 confirmation views where either font missed at least once. The outlines come from both weights of the bundled fonts.

Run `npm ci` and `npm run dev`. Open [the shared comparison](http://127.0.0.1:3421/), [Compact](http://127.0.0.1:3421/compact-study/) or [Research](http://127.0.0.1:3421/original/). Use `npm run build` for a standalone export in `out/` hosted at the root of a domain. The comparison uses the bundled fonts. The live Arial column uses locally available fonts. Pre-rendered Arial crops use macOS Arial. No Arial font files are distributed.

Each results.json contains reader outputs, ground truth, alternatives and paths relative to its own trial directory. Scoring strips outer whitespace then requires an exact match. Blanks count as errors. The inputs are isolated crops, not full scenes. Tesseract 5.5.3 uses English single-line mode at 16, 12, 11 bold and 10 pixels with increasing blur. Qwen3.5 0.8B and 2B use 12px crops resized to fit a 256 × 64 canvas. The extra Compact 10px readings are exploratory, collected after the primary analysis and excluded from it.

## Verify or replay

Use Python 3.12, Pillow 13.0.0, NumPy 2.5.5 and fontTools 4.69.1 with Brotli. The audit verifies the frozen panel, model output coverage, image hashes and zipped webfonts, then rebuilds both summaries. For browser checks install Playwright with Chromium and WebKit, then run the last command with the local server running.

```sh
python benchmark/audit.py
TRIAL=compact python benchmark/audit.py
python benchmark/check_site.py
python benchmark/check_physicians.py http://127.0.0.1:3421
python benchmark/check_physicians.py http://127.0.0.1:3421 readings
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

Each archive includes static regular and bold TTF and WOFF2 fonts for Latin text. Install the TTF files for desktop evaluation or self-host WOFF2 for web experiments. Check glyph coverage, clipping, fallback and print output before relying on a layout. Keep the included SIL Open Font License with redistributed fonts. Project code uses the [MIT license](LICENSE). Arene component and theme terms are in [app/arene/LICENSE](app/arene/LICENSE).

For reproducible reports include the trial, browser, operating system, size and a fictional example. Never submit patient data or screenshots of patient records.
