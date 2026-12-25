# Hippocratic

An open typeface experiment for reading clinical text. This repository contains the fonts, design tools, clinical cases, machine readings and website.

[**Compare Hippocratic with Inter**](https://mrmps.github.io/hippocratic/Hippocratic-vs-Inter.html) · [All 11 fonts](https://mrmps.github.io/hippocratic/) · [Download Compact](research-site/public/compact/HippocraticResearch.zip) · [Research methods and results](research-site/README.md)

![An isolated CT coordinate reconstructed from a reported confusion between I and 1](research-site/docs/biopsy.png)

**Decimal** scored 84.16% against Inter’s 81.15% on 2,048 held-out synthetic fields read by two models. Both models read `1.27` as `127` in Inter and correctly in Decimal. On `402.8 mL/h`, both got Inter right and one read Decimal as `402.5 mL/h`. Compact remains the reference release. No clinical benefit has been established.

## Start here

| Goal | Files |
| --- | --- |
| Try the typefaces | [Compact](fonts/compact/) · [Decimal](research-site/public/decimal/400.ttf) · [Bold](research-site/public/decimal/700.ttf) · [Font license](research-site/public/decimal/OFL.txt) |
| Examine the source reports | [Clinical examples](https://mrmps.github.io/hippocratic/readings/) · [MAUDE pipeline](maude/) · [Source collection](tests/SOURCES.md) |
| Reproduce the experiment | [Benchmark](research-site/benchmark/) · [Scores](research-site/public/paired.csv) · [Losses](research-site/public/regressions.csv) · [Numeric audit](research-site/public/numeric-audit.csv) |
| Change the design | [Font builds](vision/) · [Decimal outlines](research-site/benchmark/decimal_shape.py) · [Glyph search](research-site/benchmark/shared_climb.py) |
| Explore earlier work | [Label print study](label/README.md) · [Illustrated paper](label/paper/Hippocratic.pdf) · [Bottle scenes](label/bottles/) · [Nova](fonts/nova/) |

Run `cd research-site && npm ci && npm run dev` and open [the comparison](http://127.0.0.1:3421/). From that directory, install `python -m pip install -r benchmark/requirements.txt` and run `python benchmark/shared_report.py` to verify the published readings without a GPU. The [offline comparison](research-site/public/Hippocratic-vs-Inter.html) opens directly in a browser.

## Design review

The measured numeral has a foot that extends 208 design units left of the stem and 82 right. The [proposed drawing](research-site/benchmark/one_proof.py) uses 147 on both sides and shortens the diagonal. The advance width stays fixed. All published scores use the original drawing.

![Tested Decimal numeral and untested balanced proposal at matching sizes](research-site/docs/one-proof.png)

## Development history

The development searches use `OMP_THREAD_LIMIT=1 .venv/bin/python vision/research_design.py`, then `.venv/bin/python vision/research_fit.py` and `OMP_THREAD_LIMIT=1 .venv/bin/python vision/research_compact.py` with the existing study assets. The frozen evaluation builds live in `research-site/public/`. Run earlier Label scripts from `label/`.

## Earlier evaluation kit

[Download Nova 0.400 RC1 with 142 offline comparisons](fonts/nova/HippocraticNova-0.400-rc1.zip) · [Fonts only](fonts/nova/HippocraticNova.zip) · [Font license](fonts/nova/OFL.txt)

Extract the full archive and open `index.html`. The evaluation kit includes installation, fallback and rollback guidance, full scenes, exact model inputs, transcriptions, sources and file checksums. Nova scored **269/284** against **270/284** for Inter on held-out machine readings. Clinical benefit and human superiority remain unproven.

To reproduce the kit after preparing the comparison assets, run `.venv/bin/python vision/release.py`. Verify with `.venv/bin/python vision/check_kit.py` and `.venv/bin/python vision/check_release.py` after installing Playwright Chromium, Firefox and WebKit. The latter checks the unpacked offline guide in all three engines and tests a Chromium PDF export.

## Local comparison

Run the [local Next.js comparison](http://127.0.0.1:3417/) with `cd web && npm ci && npm run dev`. It uses the frozen model images and readings. Next.js renders clinical cases first. The [results](http://127.0.0.1:3417/?view=stats) and [synthetic identifiers](http://127.0.0.1:3417/?view=ids) share its Arene components. On a fresh checkout, install the Python requirements, Playwright Chromium, Bun and `npm ci --prefix compare` from the repository root first. The first run prepares missing scene assets. No production build or model inference is required.

The default [target-only review](http://127.0.0.1:3417/?q=31.4) isolates the text inside each orange box. Both Qwen models read the same pixels, scaled proportionally to fit 248 × 60 on a 256 × 64 canvas. The models receive no answer choices. Each label in a pair is transcribed separately, then both must match exactly. The truncated metoprolol order remains visible and unscored for all fonts. [One-character splits](http://127.0.0.1:3417/?review=character) show where one font read correctly and the other differed by one non-space character on the same model. [Download the crops CSV](http://127.0.0.1:3417/crops.csv).

The [full-scene trial](http://127.0.0.1:3417/?input=scene&q=31.4) also tested the models’ ability to locate fields and follow formatting instructions. Its results below are historical. The new protocol changes scale, prompting and label handling. Neither study measures human misreading rates. To reproduce the crop run after preparing the web assets, run [crop_reads.py](vision/crop_reads.py) using the pinned local MLX models, once per size, then with `--pack`. Run `node web/prepare.mjs` and `.venv/bin/python vision/check_next.py` with the dev server running.

## Glyph transfer trials

[Clinical comparisons](http://127.0.0.1:3417/g03.html) · [Meter digits](http://127.0.0.1:3417/g04.html) · [Specimen](artifacts/transfer/specimen.png)

Two three-round searches tested 410 distinct designs for I, 1 and the decimal point. G03 used five previously reproduced pairs. On [40 additional reconstructed fields](artifacts/transfer/cases.json), G03 and Inter tied on Tesseract (134/160), Qwen 0.8B (40/40) and Qwen 2B (39/40). Neither font reproduced the specific reported substitutions. G03 improved exact reads on synthetic CT markers, especially in isolation. The original medium is unclear for 26 of the 40 fields.

G04 added two substitutions reproduced with Arial on the first panel. Its separate test reuses 17 meter fields from the [101 reference comparisons](artifacts/transfer/reference.json), which also include handwriting and research examples. On the digits alone Tesseract scored G04 65/68, Inter 63/68 and G02 66/68. Both Qwen sizes read all 17 correctly in every font. These are repeat views of reconstructed text, not independent incidents or clinician outcomes. Both trials retained the known clipping issue in the maude-17564476 EHR scene. Neither replaces the release font.

To replay with the local MLX cache, fonts, OCR dependencies and Next server ready, run from the repository root. Each trial saves its search, selection, model outputs, stats and review under `artifacts/transfer` or `artifacts/transfer4`.

```sh
export OMP_THREAD_LIMIT=1
for trial in G03 G04; do
  export TRANSFER_TRIAL="$trial"
  .venv/bin/python vision/transfer.py
  set -- cases synthetic context
  if [ "$trial" = G04 ]; then set -- meter; fi
  for panel do
    .venv/bin/python vision/transfer_run.py "$panel"
    dist/vision-env/bin/python vision/transfer_run.py "$panel" --vlm
    dist/vision-env/bin/python vision/transfer_run.py "$panel" --vlm --2b
  done
  .venv/bin/python vision/transfer_fit.py
  .venv/bin/python vision/transfer_report.py
done
node web/prepare.mjs
.venv/bin/python vision/check_transfer.py
```

## Exact clinical misreadings

[Review all pairs](http://127.0.0.1:3417/confusions.html) · [Offline report](artifacts/confusions/index.html) · [Source records](vision/confusions.json) · [Outputs](artifacts/confusions/results.json)

Fifty-four unique pairs include reported incidents, reconstructions, guidance and product mix-ups. Eight handwritten examples are separate. No reader saw answer options. Of the five pairs where a reader supplied the specified alternative, three repeated at multiple sizes on the same font and reader. The CT coordinate I85 is reconstructed from a reported I versus 1 confusion. Model-only discoveries are exploratory and cannot be used as independent validation. Device defects, original screen geometry and handwriting are not simulated.

To regenerate with the environments described below, run these commands from the repository root with the Next server running for the final check.

```sh
OMP_THREAD_LIMIT=1 .venv/bin/python vision/confusions.py
dist/vision-env/bin/python vision/confusions.py --vlm
dist/vision-env/bin/python vision/confusions.py --vlm --2b
.venv/bin/python vision/confusion_report.py
node web/prepare.mjs
.venv/bin/python vision/check_confusions.py
```

## Digit outlines

[Inspect G02](http://127.0.0.1:3417/g02.html) · [Earlier G01](http://127.0.0.1:3417/g01.html) · [Experimental WOFF2 files and OFL](artifacts/shape2/G02.zip) · [Paired estimates](artifacts/shape2/stats.json) · [All readings](artifacts/shape2/reads.json)

These are machine experiments on isolated numbers and symbols. Each round used 64 development pairs and 128 distinct new synthetic pairs in both directions across four conditions. The three reconstructions and their synthetic reversals are displayed separately. Each pair contributes eight correlated observations. Confidence intervals resample whole pairs. Qwen ran on the 12 px synthetic condition and all reconstructions, with both answer orders. A blank-image batch follows the scored fields in qwen.json. No physician responses were collected.

| Errors on G02's fresh fields | Inter | D01 | Matching metrics, original digits | G02 | Arial |
|---|---:|---:|---:|---:|---:|
| CNN choice / 1,024 | 111 | 94 | 82 | 71 | 121 |
| Tesseract transcription / 1,024 | 388 | 370 | 346 | 349 | 443 |
| Qwen averaged choice / 256 | 2 | — | 0 | 2 | — |
| Qwen order changes / 256 | 185 | — | 194 | 171 | — |

G02 opens 6 and 9, subtly reshapes 3, 5, 0 and 8, enlarges the period and adds spacing. The control keeps the same metrics and punctuation. The CNN gained 3.91 percentage points over Inter (paired 95% interval 2.05 to 5.86). Tesseract returned fewer blanks (212 to 170) but more wrong nonempty strings (176 to 179). The 9 px high-noise condition defeated nearly all OCR. A follow-up at 10 px with less blur on 256 new pairs produced 75 vs 60 CNN errors and 313 vs 282 OCR errors per 1,024. This was an exploratory check after seeing the floor. Tesseract 5.5.3 used a numeric whitelist and single-line mode. Only minus and hyphen were treated as equivalent.

[First blind sheet](artifacts/shape/blind.png) showed A control, B Inter and C G01. Two blinded AI reviews preferred A and flagged the short foot on 1. [Second sheet](artifacts/shape2/blind.png) showed A Inter, B control and C G02. Both judged B and C tied. One preferred A at display sizes. These reviews cannot establish aesthetic equivalence for people. Both trials passed the scored scene boundaries. The previously excluded clipped order remains in fit.json.

The 321 and 195 designs were ranked on CNN log loss plus 0.35 times error rate, 0.001 times mean squared contour settings and 0.001 times squared tracking normalized by 68 units. Tesseract error rate was added for 21 and 10 diverse finalists. Only selection.json row one advanced per round. The first blind review constrained round two. No trial replaced the default font.

With the local pair environments, macOS fonts, cached Qwen and Tesseract installed, run from the repository root. The generated review files also open offline.

```sh
set -e
for trial in G01 G02; do
  export GLYPH_TRIAL=$trial
  for phase in search select eval layout; do
    dist/pair/env/bin/python vision/shape_$phase.py
  done
  if [ "$trial" = G02 ]; then dist/pair/env/bin/python vision/shape_replication.py; fi
  dist/pair/env/bin/python vision/shape_stats.py
  for phase in pack verify proof; do
    .venv/bin/python vision/shape_$phase.py
  done
done
node web/prepare.mjs
.venv/bin/python vision/check_shapes.py
```

## Two possible readings

[Inspect each pair locally](http://127.0.0.1:3417/decisions) · [Model scores](artifacts/pair/decisions.csv) · [Research fonts](artifacts/pair/D01.zip) · [Settings](artifacts/pair/selection.json)

The pair experiment asks which of two strings is visible. Three reconstructed fields use the reported lens, printout and troponin readings below. The comparison isolates the numeric portion. Reverse readings are experimental controls. These cases were known before development and are reported separately from synthetic evaluation. No physician responses were collected.

D01 recorded 13 errors on 376 reserved readings versus 19 for Inter with the trained reader. Its advantage in log loss has a paired 95% interval spanning zero. For the same fields, Qwen made 34 errors versus 36 after averaging both orders. The template matcher made 70 versus 63. Qwen was correct in both orders on 131 D01 fields and 127 Inter fields. The trained reader and Qwen tied at 12/12 on the physician reconstructions for both fonts. See the [full results](artifacts/pair/summary.json). Keep Nova as the release candidate.

The [visual reader](vision/pair_train.py) compares an 88 × 20 grayscale field to two references rendered in Tahoma. Reversing the choices negates its logit. Its 19,952 parameters were trained on 15,000 balanced examples using Georgia, Verdana, Courier New, Times New Roman and Trebuchet MS. A single temperature was fitted on 1,600 separate examples. The [template check](vision/pair_logit.py) uses a logistic model fitted on 3,000 examples from the same source. These two readers share the references and are not independent evidence. A [frozen Qwen3.5 0.8B reader](vision/pair_qwen.py) uses the first A/B token logits in both orders. Its score is the mean support assigned to the same string after reversing the choices. This conditional score has no human calibration.

The [search](vision/pair_climb.py) freezes all three readers. It evaluates 96 initial settings and local changes around the best five. The objective is mean negative log probability of the correct option plus a quadratic penalty for geometric departures from Nova. The final eight add Qwen loss on 16 development pairs in two conditions. Within each pair every font sees both directions with identical simulated noise and alignment. The split groups numeric values across sign and trailing-zero variants. One pair overlapping the prior pump experiment was removed before scoring, leaving 47 reserved synthetic pairs. Twelve reported-direction readings per font represent three underlying incidents, each in four conditions.

[Repeated rendering results](artifacts/pair/repeat.json) vary alignment, noise and blur 16 times on the same reserved strings after selection. Confidence intervals resample whole text pairs. D01 retains Nova's numeral outlines and enlarges the advances by 52 units per digit and 64 units per period at 2,048 units per em. It remains an experimental font. The [geometry audit](artifacts/pair/fit.json) covers the previous 583 placements and preserves the known clipped exclusion.

To reproduce on the original Mac, use the existing vision environment and the cached Qwen model. Run these commands from the repository root. Training can vary by hardware. The archived model, scores and fields preserve the observed run.

```sh
uv venv --python 3.12 dist/pair/env
py=dist/pair/env/bin/python
uv pip install --python "$py" torch==2.16.0 numpy==2.5.5 pillow==13.0.0 fonttools==4.74.1 brotli==1.2.0
"$py" vision/pair_data.py
"$py" vision/pair_train.py
dist/vision-env/bin/python vision/pair_logit.py
"$py" vision/pair_climb.py
dist/vision-env/bin/python vision/pair_qwen.py dist/pair/q.json artifacts/pair/qwen.json
"$py" vision/pair_repeat.py
"$py" vision/pair_scenes.py
.venv/bin/python vision/pair_fit.py
"$py" vision/pair_report.py
node web/prepare.mjs
.venv/bin/python vision/check_decisions.py
```

## Reported misreadings

[Compare the 504 matched rows locally](http://127.0.0.1:3417/misreads) · [Source register](vision/misreads.json) · [Pixel evidence, raw readings and trial fonts](artifacts/misreads/proof.zip) · [Masked specimen](artifacts/misreads/blind-1.png)

A targeted screen of 2,104 distinct FDA device records returned 1,861 complete responses and 243 partial responses. The three anchor FDA accounts were complete. The examples are reconstructions and some contain unsafe notation. They are for typography evaluation only. They cannot estimate incident frequency.

- A [surgeon and circulating nurse](https://api.fda.gov/device/event.json?search=mdr_report_key:2128516) missed a small negative lens marking. The model and powers come from the report. Sign placement is reconstructed.
- [Physicians misread a lab result](https://api.fda.gov/device/event.json?search=mdr_report_key:3758643) as 75000 instead of <75.000. The original surface and typeface are unknown.
- An [ophthalmic surgeon](https://crstoday.com/articles/2011-aug/my-most-difficult-case-incorrect-iol-power) recalled reading a printed −2.00 D as 0.00 D and suspected defocus.
- An [attending physician](https://api.fda.gov/device/event.json?search=mdr_report_key:2973890) misread smaller fractional digits after a pump update. No exact numbers were reported. Six development and twelve separate evaluation pairs compare simulated 65% fractional digits with uniform sizing.

The [search](vision/misreads.py) changes period scale, period advance, digit advance, numeric stroke weight, sign scale and minus thickness. Cost is five per exact alternate substitution and one per other miss. A keyboard hyphen and mathematical minus count as the same sign. Raw strings are preserved after outer whitespace trimming. Lowest cost wins, then lowest design ID. The 24 initial settings lead to 18 local refinements around the first three leaders. Six sign settings include the unchanged sign control. The physician pairs remain out of selection. Reverse directions are controls. The 50 medication names were used in earlier experiments.

**Nova remains the release candidate.** The selected P03 / S00 trial adds 40 font units of digit advance. Inter, Nova and the trial each matched 20/24 readings in the reported direction, and none reproduced a designated swap. All four misses for each face were outputs with an extra closing angle bracket, sometimes with a unit case change. The four conditions and two models cover just three physician pairs.

Across all strata, excluding the same malformed ribavirin model task for every face leaves 984/1,007 matches for the trial, 983 for Nova, 979 for Inter and 977 for Arial. The net change against Nova came from Cyrillic substitutions in blood-gas text. On the 56 replayed comparisons Nova and the trial tied. See [raw evaluation rows](artifacts/misreads/evaluate.json), [sensitivity](artifacts/misreads/sensitivity.json) and [fit check](artifacts/misreads/fit.json).

Only the field enters the models. The web frames illustrate context. The four conditions use supersampled grayscale, fixed blur, and rescaling to a 256 × 64 canvas. Neither the simulated blur nor model transcriptions are calibrated to human performance. Repeated conditions and two related models do not create independent clinical observations.

After the standard comparison setup, use the pinned [vision dependencies](vision/requirements.txt) on Apple Silicon with the cached Qwen revisions from [run.py](vision/run.py), macOS Arial and the repository’s normal Playwright environment.

```sh
py=dist/vision-env/bin/python
for stage in search refine signs evaluate; do
  "$py" vision/misreads.py "$stage"
  "$py" vision/misreads.py "$stage" --2b
done
"$py" vision/misread_report.py
.venv/bin/python vision/misread_fit.py
"$py" vision/misread_replay.py
"$py" vision/misread_replay.py --2b
"$py" vision/misread_report.py
node web/prepare.mjs
.venv/bin/python vision/check_misreads.py
```

The [replay](vision/misread_replay.py) checks both readers on all three physician cases and any comparison with a miss in any font, using reversed order and 6.25% smaller content. It measures sensitivity on a selected subset. The [blind sheet](vision/misread_blind.py) randomizes positions for a new review. Keep its key hidden until scoring. The archived [review](artifacts/misreads/visual.json) belongs only to the original sheet.

## Blind reading test

Open [the timed test](http://127.0.0.1:3417/read). Focus on the orange box, press Space or select Show image, then type the boxed text and press Enter. Capitalization, punctuation and internal spaces count. The default is 12 simulated clinical scenes at 350 ms each, shown once per font. Half start with Nova. The second block shuffles the repeats with at least half a block between presentations. New sessions favor previously unseen text.

Both readings are excluded if the display changes during a flash, the scene width changes between readings or the measured duration differs by more than 40 ms. A skip counts as a miss. Compare first presentations separately to check for recall. After two tests at the same duration, scene width, protocol and font version, select **Combine matching tests** to review the earliest pair for each text and case. Later repeats are omitted even if the earlier session used another duration or had an interruption. Use one reader and display per browser profile. Clearing history resets repeat detection. The last 20 completed sessions stay in browser storage. Download JSON for offline analysis.

With the server running, run `.venv/bin/python vision/check_read.py` to check desktop and mobile in isolated browsers. The screenshots, timing report and scripted answers under `dist/read-check` are synthetic QA data.

### Offline reader panel

[Coordinator kit](artifacts/interlab/Hippocratic-reader-panel.zip) · [Instructions](vision/panel-guide.txt)

The pilot uses four randomly ordered blocks of 24 distinct targets. Each volunteer opens just one self-contained Reader HTML file. A different volunteer sees the complementary version at the same 350 ms duration. This avoids recall from showing one volunteer the same case twice. The two readers see opposite fonts at each position. Each block has one identical-image control, scored separately. The single-reader site omits identical-image comparisons.

The kit includes a local Python scorer. It separates unmatched files, display settings, controls and interrupted readings. Use one export per independent reader. All results are descriptive. No participant responses are included or automatically collected.

After preparing the site assets, rebuild with `.venv/bin/python vision/package_panel.py` using Node 24. The randomized assignment is frozen in `vision/panel-order.json`. Verify the files with `.venv/bin/python vision/check_panel.py`. Its scripted inputs and output report under `dist/panel-check` are synthetic.

## Hippocratic Nova 0.400

[Experimental font kit](fonts/nova/HippocraticNova.zip) · [Inter comparison](http://127.0.0.1:3417/?review=held) · [Held-out wins](http://127.0.0.1:3417/?review=held-win) · [Held-out regressions](http://127.0.0.1:3417/?review=held-loss) · [Scores](vision/nova-results.json) · [All search readings](artifacts/interlab/search.csv.gz)

Nova is an Inter derivative for Latin clinical text. The kit contains regular and bold TTF and WOFF2 files, CSS, a Greek web fallback, installation notes and the SIL Open Font License. Check widths, line breaks and fallback coverage in your application. Use the supplied CSS for the same Greek behavior as the benchmark.

The selected cut, V32, has a barred capital I, a curved foot on lowercase l, a 6% wider O, 2% more x-height, a larger decimal and extra spacing around narrow letters. Median width increased by 1.43% in regular and 1.37% in bold at 14px over 217 distinct strings. Short strings can grow much more. See [measured widths](artifacts/interlab/widths.json).

| Paired exact readings | Inter | Nova | Nova wins | Nova losses |
|---|---:|---:|---:|---:|
| Design search | 735/772 | 748/772 | 18 | 5 |
| Shared text | 94/108 | 94/108 | 0 | 0 |
| Held out | 270/284 | 269/284 | 3 | 4 |
| Held out with tighter crops | 263/284 | 265/284 | 6 | 4 |
| Additional medication names | 938/962 | 939/962 | 10 | 9 |

Nova missed the four-net-fix target. The held-out deficit came from a single syringe reading of `100 UNITS/ML`. Removing the two-pixel top and bottom margins changed 15 verdicts. The supplemental check used 107 synthetic medication-name examples with the locked font. Empty model tags preceded an otherwise correct Inter reading of `tobramycin` in the fax scene. Removing empty tags ties the two fonts at 939/962. Both fonts were perfect on 23 of 28 held-out cases. The split controls exact case-folded rendered text, not drug families or every spacing variant. These results give no reliable evidence of better human legibility. [Inspect flagged cases](http://127.0.0.1:3417/?review=audit) · [Output audit](artifacts/interlab/audit.json) · [Geometry](artifacts/interlab/geometry.json) · [Sensitivity](artifacts/interlab/padding.csv) · [Medication check](artifacts/interlab/medications.csv)

![Inter and Hippocratic Nova in the same clinical samples](artifacts/interlab/specimen.png)

Four rounds compared 34 designs on 386 placements across 80 cases, using the corrected crops. The search excluded all 28 held-out cases, nine cases sharing either label with those cases after case folding, and one truncated placement. The 54 shared-text placements appear only in overall results. The original Inter baseline and its aggregate test score were known before this search. Only the selected Nova variant was run on the held-out set.

The reward uses the mean exact transcription percentage across cases, minus 0.5 points per missing visual point out of ten and two points per new overflow flag. A design must match or beat Inter's blinded score in its round and introduce no new layout flags. A single model reviewer assessed form, spacing and small-size recognition on shuffled specimens. The four rounds varied glyph widths, x-height, weight, spacing, decimal size, zero marking, letter openings and the shapes of I, l and O. The last round isolated I and O changes around V03.

<details>
<summary>Reproduce the Nova comparison on Apple silicon</summary>

Prepare the Next.js assets as above. Install the pinned MLX environment from [vision/requirements.txt](vision/requirements.txt) at `dist/vision-env`, with both model snapshots from [run.py](vision/run.py) cached. Run the commands below in Bash from the repository root. The control step checks every stock Inter scene against the original image hashes. The replay commands verify the frozen specimen sheets. The subjective reviews are stored with those sheets.

```bash
set -e
py=.venv/bin/python
lab=vision/inter_search.py
"$py" vision/inter_design.py
"$py" "$lab" capture control Inter
"$py" "$lab" capture first V{01..12}
"$py" "$lab" capture second V{13..20}
"$py" "$lab" capture third V{21..28}
"$py" "$lab" capture fourth V{29..34}
for n in 1 2 3 4; do "$py" vision/inter_judge.py round$n --replay; done
read_crops() {
  dist/vision-env/bin/python "$lab" read "$1" &
  small=$!
  dist/vision-env/bin/python "$lab" read "$1" --2b
  wait "$small"
}
for phase in first second third fourth; do read_crops "$phase"; done
"$py" "$lab" select first second third fourth
winner=$("$py" -c 'import json;print(json.load(open("dist/interlab/selection.json"))["winner"])')
"$py" vision/inter_design.py "$winner"
"$py" "$lab" capture test "$winner"
read_crops test
"$py" "$lab" pack
"$py" vision/nova_external.py capture
read_crops external
"$py" vision/nova_external.py report
node web/prepare.mjs
for model in --08b --2b; do dist/vision-env/bin/python vision/nova_padding.py "$model"; done
"$py" vision/nova_padding.py --report
"$py" vision/nova_geometry.py
"$py" vision/check_nova.py "$winner"
"$py" vision/check_next.py
"$py" vision/nova_specimen.py
```

The [audit script](vision/nova_audit.py) runs with the vision environment on the capture machine. It requires original local inference caches from the historical runs and all four search rounds. The [frozen audit CSV](artifacts/interlab/audit.csv.gz) lists 85,866 exported model outputs including repeated inputs across experiments, controls and unscored rows. Categories are heuristic review flags. They do not change strict scores. The geometry audit requires the original local fonts. Run `node web/prepare.mjs` after refreshing audit artifacts.

</details>

## Post-release-candidate experiment

[400 side-by-side comparisons](http://127.0.0.1:3417/confirmation/index.html) · [Offline gallery](artifacts/interlab/Hippocratic-100-strings.zip) · [Frozen criteria](artifacts/interlab/round5-plan.json) · [Masked review](artifacts/interlab/round5.json) · [Raw readings](artifacts/interlab/unseen.csv)

Eight further designs varied the dot on i, the spacing and foot of l, the arms of I and a base on 1. The blinded model review required a score at least as high as both Nova and Inter. V35 enlarged the dot on i by 15%. It matched V32 on 748/772 search readings and the 8.8/10 visual score. Equal weighting by case favored V35 by 0.10 percentage points. We advanced only V35 alongside the frozen V32 and Inter controls.

The follow-up used 100 synthetic strings that differ from earlier clinical and supplemental targets even after removing spaces and ignoring case. Each string used the same four templates. Lab values in medication layouts test transcription only. The two Qwen models saw one isolated field each. The same crops and unchanged pixels can recur across fonts. The 95% interval resamples whole strings, keeping the four layouts and both models together.

| Fresh strings | Inter | Nova V32 | Trial V35 |
|---|---:|---:|---:|
| Medication names | 391/400 | 383/400 | 384/400 |
| Measurements | 239/240 | 239/240 | 239/240 |
| Lab values | 158/160 | 160/160 | 160/160 |
| All | 788/800 | 782/800 | 783/800 |

V35 missed the selection criteria and remains experimental. Its difference from Inter was −0.625 percentage points (95% case bootstrap interval −1.625 to +0.375). All 47 misses came from the smaller model. Three included malformed output. Both Nova designs preserved the capital I in `2.15 mIU/L` where Inter lost it twice, but both changed `5.25 mL/h` to `5.25 mL/m` in one chart reading. The same two drug names accounted for eight misses per font. No observations were discarded. See the [audit of 9,348 readings](artifacts/interlab/round5-audit.csv.gz).

<details>
<summary>Reproduce the follow-up after the original search</summary>

Use the same Bash session, environments, read_crops function and frozen specimens as above.

```bash
"$py" vision/round_five.py --capture
"$py" vision/inter_judge.py round5 --replay
read_crops fifth
"$py" vision/confirm_five.py select
"$py" vision/confirm_five.py capture
read_crops unseen
"$py" vision/confirm_five.py report
dist/vision-env/bin/python vision/audit_five.py
dist/vision-env/bin/python vision/confirmation_gallery.py
"$py" vision/check_confirmation.py
node web/prepare.mjs
```

</details>

## Earlier Liberation Sans designs

A clinical typeface experiment for software that already fits its text tightly. Version 0.102 changes just two glyphs in Liberation Sans 2.1.5. Short horizontal bars distinguish capital I from lowercase l. A compact period with rounded corners gives a faint decimal more ink. The build rejects tall, narrow, or off-center dots. Both changes apply everywhere, including ordinary prose.

[Download the original font kit](fonts/Hippocratic.zip) · [Print specimen](examples/comparison.pdf) · [Word sample](examples/handoff.docx) · [Evidence index](tests/SOURCES.md) · [Device reports](maude/README.md)

![Same synthetic medication list, results and specimen label in two typefaces](artifacts/demo-1280.png)

## Hippocratic Refined 0.310 · original full-scene trial

[Download the experimental kit](fonts/refined/HippocraticRefined.zip) · [All readings](http://127.0.0.1:3417/bench.csv) · [Held-out fixes](http://127.0.0.1:3417/?review=held-wins) · [Regressions vs Arial](http://127.0.0.1:3417/?review=loss&input=scene)

Among 15 fonts, Refined had 878 exact transcriptions of 1,166, compared with 851 for Arial. The two related models read 117 source-linked examples across 583 simulated placements. The design search excluded the four arrow placements. Each case contributes equally to reward, which subtracts half a percentage point per missing visual score point and two per newly clipped placement. The blinded model score must reach 7 of 10. Juniper was the highest-scoring variant of ten. It fixed three held-out reads relative to Clinical and lost none, all gains in medication administration. Inter led on the held-out split with 215 exact reads to Refined’s 213. This comparison does not establish human performance or which fonts a particular hospital uses.

[Masked judge scores](vision/aesthetic-judge.json) · [Search and validation](vision/refine-results.json) · [Training outputs](artifacts/refine/search.csv.gz). To reproduce the comparisons, see [peer captures](vision/peers.py) and [refinement](vision/refine.py). Run `.venv/bin/python vision/check_next.py` with the server running to check the table and verify image hashes. The additional platform font files are local to the capture machine. Live type requires those fonts to be installed. The images are frozen.

The Next.js app includes selected [Arene source components](https://github.com/arc1hq/arene/tree/3072375b760e97ebf78fe93a399e13d8d332f9cb/packages/ui) under [MIT](web/arene/LICENSE). The dev script compiles their StyleX rules before starting Next.js with Turbopack.

Older experiments below include archived site links and earlier benchmark counts. Use the local Next.js table above for current comparisons.

## Experimental clinical fonts 0.300

[Hippocratic Signals](https://hollow-walrus-e2aq.here.now/signals.html) changes only ↑ and ↓ in regular and bold. The arrows grow from 0.50 to 0.67 em. Check line fit before adopting the [font kit](https://hollow-walrus-e2aq.here.now/Signals.zip). All 579 original clinical placements without arrows matched the old images pixel for pixel. On the four ↑80 placements the new cut fixed six reads and lost none. After screening 12 designs on eight trend strings, we tested 32 more strings in four settings. Across both models, exact reads rose from 20 to 159 of 256, with 142 fixes and three regressions. The six-column table shows the same challenge for Inter (204 exact), Geist (178), Hippocratic Clinical (151) and Source Sans 3 (76). Each boxed region is enlarged below the original image. This is a targeted stress test. Arrows are rare in the original table. [Raw readings](fonts/signals/results.csv) · [Visual proof](artifacts/Signals.png)

[Hippocratic Clinical](https://hollow-walrus-e2aq.here.now/?scope=source&left=Hippocratic&right=Clinical) is a broader experiment. It changes the regular i, l, arrows and spacing around narrow letters. Bold stays unchanged. We screened 432 lowercase l variants at four sizes and compared [68 designs across successive rounds](fonts/clinical/search.csv). Compare scores within rounds because the inputs differ. Regular text used 1.85% more total width across 217 strings. Adjacent glyph contacts under the raster check fell from 14 to four. [Visual proof](artifacts/Clinical.png) · [Fit diagnostics](artifacts/Clinical.json)

The Clinical finalist gained 18 exact reads across 1,166 comparisons with 0.102. On [142 placements withheld by first string](https://hollow-walrus-e2aq.here.now/?scope=source&left=Hippocratic&right=Clinical&split=held) it fixed seven and lost eight. On [fresh synthetic cases](fonts/clinical/fresh.csv), 107 new medication names appeared individually in four settings and in 53 EHR pairs. The finalist fixed 28 name readings and lost 32. Its gain on eight trend strings prompted the separate Signals search. Dew is a diagnostic variant with the i change and arrows. No human preference or patient safety benefit has been established.

To repeat, build the room and use the two Python environments below. Each capture command writes a new working manifest and saves a copy under dist/climb. Run both model commands after **each** capture, before starting the next one. Checkpoints are shared by image hash and prompt.

```sh
python vision/climb.py all Clinical Hippocratic
# In the MLX environment
python vision/read_table.py --climb
python vision/read_table.py --climb --2b
# Back in the build environment
python vision/clinical_kit.py Clinical
python vision/type_review.py Clinical
```

For Signals use `python vision/climb.py blind Signals Hippocratic`, `python vision/climb.py all Signals Hippocratic` and `python vision/climb.py arrows Signals Hippocratic Clinical Inter Geist Source`, reading each manifest as above before running `python vision/signals.py`. For the extra name challenge use `python vision/climb.py fresh Clinical Hippocratic Dew`, read that manifest and run `python vision/fresh.py`. Run `python vision/terminals.py` to replay the l geometry screen. Clinical font selection used the seed, train, detail, labels and curve phases in [climb.py](vision/climb.py). The isolate phase investigated regressions afterward. The original table, held subset and new challenges use the same two model revisions and exact-match rule.

## Hippocratic ID 0.200

[Compare 437 ID pairs](https://hollow-walrus-e2aq.here.now/id.html) · [Try a custom label](https://hollow-walrus-e2aq.here.now/specimen.html) · [Download TTF, WOFF2, CSS and OFL](https://hollow-walrus-e2aq.here.now/HippocraticID.zip) · [Review measurements](https://hollow-walrus-e2aq.here.now/id-results.html)

This opt-in face supports uppercase A–Z, digits, space and hyphen. It changes the capital I, digit 1 and zero. Use only for matching identifier fields and preserve the original text. The ID prefix and the identifier may take extra space. Check fit with real field widths before adopting. [Installation notes](fonts/id/INSTALL.txt)

On 48 fresh six-character codes at two settings, Qwen3.5 2B transcribed 94/96 correctly with the candidate, 92/96 with the first trial and 72/96 with Hippocratic. The 0.8B model scored 70/96, 63/96 and 58/96 respectively. Both remaining 2B errors substituted zero for O. These are synthetic tests, with repeated codes across conditions. Performance differed at smaller sizes. The [32-item human exercise](https://hollow-walrus-e2aq.here.now/trial.html) includes the new candidate. It records time through submission, including typing. Human benefit and appearance preferences remain unverified.

After building the room, regenerate the recorded design search in the model environment with `python vision/search.py` for discovery, then repeat with `--test Flag`, `--test Aligned --aligned` and `--confirm`. Run each command with and without `--2b`. The three stages use separate strings. The spacing-adjusted revision reuses the smaller-size evaluation. Run `python vision/spacing.py` for integer-origin 50% mask gap checks, then rebuild the room to package and score. The scanner flags neighboring ink on any shared scanline, which is a design warning rather than a measured reading error. Run `python vision/check_id.py http://127.0.0.1:8000` with the actual preview port to verify the download and capture the specimen in Chromium, Firefox and WebKit.

## Compare clinical writing

The [scrolling table](https://hollow-walrus-e2aq.here.now/) opens with four selectable fonts and 554 writing pairs in 1,457 rows across 18 settings. The original 117 examples account for 583 rows. The [ID table](https://hollow-walrus-e2aq.here.now/id.html) compares four fonts across the other 874 rows. Its [437 fictional pairs](scenes/id-pairs.ts) include 160 distinct substitutions observed in saved model runs and 277 constructed contrasts. A linked CSV documents one observation of the named error on a synthetic crop. The surrounding label is illustrative. The **Priority examples** filter keeps nine cases in 11 placements selected for a specific visual mechanism. Choose **Group by writing** to keep all settings for a pair together. Try the [dropper bottles](https://hollow-walrus-e2aq.here.now/#maude-349530), [truncated names](https://hollow-walrus-e2aq.here.now/#maude-17564476) or [radiology viewer](https://hollow-walrus-e2aq.here.now/#maude-559503~pacs).

The [identifier exercise](https://hollow-walrus-e2aq.here.now/trial.html) compares four styles on 32 fictional IDs. Each style sees eight different codes, balanced across the four combinations of O/0 and I/1. It is an informal transcription exercise. Duration depends on browser scheduling, content differs across styles and responses can include memory and typing errors. The prototype in [identifier.py](scenes/identifier.py) changes the width of I and dots zero. It is limited to the demonstration and does not replace the released fonts.

[scenes/cases.ts](scenes/cases.ts) defines the text, possible confusion and plausible settings. [scenes/build.ts](scenes/build.ts) joins these by ID with evidence in [maude/results.json](maude/results.json) and produces JSON and CSV. The table renders nearby scenes as you scroll. Meter comparisons use typeset simulations. Fixed LCD segments in the [original reading room](https://hollow-walrus-e2aq.here.now/read.html) cannot change font. That view retains first impressions, notes and source links.

The setting and layout are illustrative. Some pairs are reconstructions or controls drawn from speech, handwriting or policies. Pair order does not indicate the intended treatment or establish error direction or frequency. No scene establishes that a font caused or prevented an error. Never use these examples for care.

With Bun, the project requirements and Playwright Chromium installed, run `npm ci --prefix compare` and `python scenes/render.py` from the repository root. Serve `dist/room` over HTTP. The build also creates `dist/clinical-scenes.zip` with the original 117 reading-room images. Keep the ID order in `scenes/settings.json` stable because the illustrations use those variant indices.

## Transcription in context

The [full table](https://hollow-walrus-e2aq.here.now/) and [ID comparison](https://hollow-walrus-e2aq.here.now/id.html) show live type next to the fixed 320 × 160 model inputs. The [CSV](https://hollow-walrus-e2aq.here.now/bench.csv) includes each target, prompt, reading, comparison with Liberation Sans and SHA-256 of the decoded RGB bytes. Base means Liberation Sans, Candidate means Hippocratic ID and IDTrial means the first ID trial.

The ID set has 874 placements with two independently rendered codes in six fonts. The other 583 placements have four fonts plus Hippocratic ID for two radiology scenes. Both Qwen3.5 models use greedy decoding on the same images. Identical pixels and prompts share a prediction. Counts include repeats. A win fixes a baseline error and a loss introduces one. Scoring trims outer whitespace and requires the entire remaining string to match, including case, units and any requested separator. Model failures can reflect cropping, surrounding labels or formatting. These examples cannot estimate human reading error rates.

The orange outlines are browser overlays. Regenerate the clinical rectangles with `python vision/boxes.py` after building the room, then run `python vision/pack_table.py --stage`. The room build uses the frozen inputs and results in `vision/table`. To regenerate them, build the room, run `python vision/id_capture.py` and `python vision/clinical_capture.py`, then run `python vision/read_table.py` and `python vision/read_table.py --2b` in the Apple Silicon environment below. These two jobs can run together. They resume from `dist/benchmark/{08b,2b}.jsonl`, so move those files aside for a fresh run or when changing model settings. Run `python vision/pack_table.py` and serve the room. Run `python vision/check_table.py http://127.0.0.1:8000` against that server to verify the pixels, labels, font changes and filters. Screenshots and a report go to `dist/table-check`.

## Machine transcription experiment

[Explore the matched readings](https://hollow-walrus-e2aq.here.now/vision.html) or inspect [the CSV](vision/results.csv). Qwen3.5 0.8B and 2B read 1,476 distinct synthetic crops per model, covering 1,792 font and condition combinations each. Identical pixels share one prediction. For the 192 difficult identifier conditions per font, the 2B model read 121 exactly in Liberation Sans, 141 in Hippocratic and 171 in the ID trial. The corresponding 0.8B counts were 61, 76 and 88. Both models read every decimal and integer crop correctly.

The trial gained 32 and lost 2 versus Hippocratic on 2B, using 5.6% more width in aggregate. These are repeated conditions on a deliberately difficult set. The fonts share many glyphs, both models are from the same family, and token probabilities are uncalibrated. Errors can come from language priors, casing or the image processor. Human speed, reading effort and preference require independent measurements. The model result alone cannot establish a safer design.

To repeat on Apple Silicon, first build the reading room as above. In a separate Python 3.12 environment install [vision/requirements.txt](vision/requirements.txt). Run `python vision/run.py`, then `python vision/run.py --2b`, then `python vision/report.py` to replace the recorded results. [Model revisions, prompt and input font hashes](vision/models.json) accompany the predictions. The source images are arranged by sorted pixel hash in [crops.png](vision/crops.png), 32 per row. Serve `dist/room` and run `python vision/check.py http://127.0.0.1:8000` in the Playwright environment with the appropriate port.

## [Try Hippocratic Scan](https://pastel-pulsar-kq2h.here.now/lab/index.html)

This separate experimental font uses OpenType contextual alternates to underline the numeric part of a measurement. Type `Propranolol20mg` and remove the final letter to see the cue disappear. The rules match local character patterns. They cannot validate a dose or recover clipped text. Style boundaries and unsupported separators can split a match. Research only.

After installing the Python dependencies and Playwright Chromium, run these from the repository root before building the explorer.

```sh
python lab/build.py
python lab/screen.py
python lab/print.py
python lab/check.py
```

Open `dist/lab/index.html` for the script-free demo. The adjacent JSON and PNG files record shaping, screen and print results. The screen check measures added ink under the number, including in low contrast. The thermal simulation checks whether a decimal remains separate from surrounding ink at 5–8 pt in a 16 mm field. The two numeric strings come from [report 648844](https://api.fda.gov/device/event.json?search=mdr_report_key:648844) and [report 976225](https://api.fda.gov/device/event.json?search=mdr_report_key:976225). These are simulated conditions. Physical printers and clinical decisions remain untested.

## Explore the cases

[Start with a reported misread](https://pastel-pulsar-kq2h.here.now/#case=maude-1544104&test=31&group=reading) or [inspect a remaining failure](https://pastel-pulsar-kq2h.here.now/#case=maude-17564476&test=37). Pick a baseline in **Before**. Select **Next failure** to inspect an image where Hippocratic still fails, or **Next improvement** to see an image the baseline failed and Hippocratic passed.

The 22 reported misreads are an editorial subset of 117 source-linked fixtures. They describe a visual misinterpretation in the report or safety summary. Some strings are reconstructed. Other cases include selection errors, policy examples and nonvisual mechanisms. Another 153 synthetic probes are listed separately. The evidence is heterogeneous and the simulations cannot estimate the probability of a clinical error.

The reference build compares 11 typefaces. **Rank fonts** restricts its denominator to cases supported by every loaded face. Among the 115 shared source-linked cases, Tahoma failed 1,020 conditions, Geist 1,157, Inter 1,237, Arial 1,445, Hippocratic 1,567 and Liberation Sans 1,756. Each face had 14,490 conditions. This test rewards surviving ink and can favor wider or heavier faces. It does not measure real reading speed or provide an Epic default.

Every source-linked case still has at least one failure. A blank string or two identical masks fail. The explorer flags one or two differing pixels as a weak pass. No case meets the exploratory 10× target against Liberation Sans, which requires at least a 90% reduction in failed masks. Even that result could not demonstrate a 90% reduction in clinical errors.

## Try it in a sandbox

Install both TTF files for desktop use, or serve the [fonts folder](fonts) from your application. No JavaScript, external service, patient data, special OpenType settings or medication dictionary is required to use the font.

```html
<link rel="stylesheet" href="/fonts/hippocratic.css">
<style>
  .preview { font-family: Hippocratic, Arial, sans-serif; }
</style>
<div class="preview">Illness history · metFORMIN · IL101 · 0.5 mL</div>
```

Open [the offline demo](examples/index.html) in a browser. Change the size and try the ink threshold slider. The two panes receive identical text. The example is synthetic. The Word file references the installed family. The PDF includes subset fonts. Neither requires a live chart.

Use a scoped class on a read-only test surface. Leave icons, barcodes, imported rich text and unsupported scripts on the original stack. Check both weights, zoom, fallback, clipped fields, printed labels and screen sharing. Remove the class to roll back. The family ships regular and bold upright only. No Epic, Oracle or other EHR integration has been certified.

## Results from the reference run

macOS arm64, Python 3.12. Lower counts are better. Each count describes a rendering condition. Repeated transformations of one string are correlated.

| Failure | Liberation Sans | Hippocratic | Conditions |
| --- | ---: | ---: | ---: |
| I and l identical or either blank | 119 | 50 | 270 |
| I and 1 identical or either blank | 29 | 15 | 270 |
| Standalone period lost | 54 | 22 | 270 |
| Decimal invisible in four incident-derived strings | 135 | 60 | 576 |
| Decimal invisible in 100 synthetic strings | 3,482 | 1,416 | 14,400 |
| No clear column between adjacent glyphs | 10 | 10 | 1,110 |
| Text wider than a fixed column across three engines | 966 | 966 | 9,792 |

The font preserved the 2,327 mapped code points in each weight. All 76,676 HarfBuzz comparisons matched the baseline. None of 9,792 browser comparisons changed text dimensions, line geometry or introduced overflow. An optional [local Arial audit](artifacts/arial.json) matched 3,264 Chromium layout comparisons on this Mac. Existing clipping remains a product issue.

**Clinical benefit is unknown.** These tests cannot estimate reading errors, patient harm or liability. They do not establish superiority over every hospital font. A wrong but legible selection remains wrong. Preserve local capitalization, safe notation rules, decision support and verification workflows.

## Why the stress test still shows failures

The [117-specimen experiment](maude/results.json) compares raster masks over 14,742 conditions. Hippocratic fails 1,599, down from 1,788 with Liberation Sans. Twelve specimens improve and 105 tie. No condition passes the baseline and then fails with Hippocratic. These counts overlap the smaller tests above.

Of the 1,599 remaining failures, 1,577 involve simulated blur. The 22 without blur all occur in the same 72 px crop of two metoprolol formulations. Pixels outside the field cannot be recovered by a typeface. The unmodified cropping test stays in the report.

For a web application with flexible row heights, put a block inside the existing cell.

```html
<td><div class="hippocratic-label">metoprolol succinate</div></td>
```

The optional style allows the row to grow. In the [browser checks](artifacts/browser.json), all 84 narrow label samples overflowed before wrapping. All fit after wrapping. Test fixed-height and virtualized tables separately. Prefer more horizontal space where possible.

## Reproduce

Use Python 3.12 in an isolated environment. The build uses the bundled unmodified upstream files. Network access is needed for development dependencies and browser installation.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium firefox webkit
python verify.py
```

To rebuild the explorer, use Node and npm alongside the Python environment. After the steps above, run the following.

```sh
npm ci --prefix compare --ignore-scripts
python compare/build.py
python compare/check.py
python -m http.server 8147 --bind 127.0.0.1 --directory dist/explorer
```

The gallery sets each pair in local Arial, Liberation Sans and Hippocratic. It labels the fallback when Arial is unavailable. Eight pairs use exact excerpts from report narratives, including units where supplied. The pixel tests retain their original benchmark strings.

The default pixel comparison includes eight open faces. To include locally installed Arial, Tahoma and Verdana on macOS, use `python compare/build.py --desktop /System/Library/Fonts/Supplemental` instead. The comparison publishes rendered images and version hashes. Desktop font binaries stay local. The Latin subsets from Fontsource have limited glyph coverage. Missing characters exclude the affected face from that case. [Comparison data](https://pastel-pulsar-kq2h.here.now/comparison/index.json) stores failed and weak condition indices per weight. The index is 9 × size index + 3 × blur index + cutoff index, all zero based.

Run `python tests/browser.py --arial` separately on a machine with Arial and Arial Bold installed. The local face must load. A mismatch fails the audit. No Microsoft fonts are bundled.

- [Shaping](tests/shaping.py) compares both shipped formats with the source outlines, coverage and advance widths. HarfBuzz compares glyph IDs, clusters, positions and advances for printable ASCII pairs, 10,000 decimal strings and the source fixtures, with kerning on and off.
- [FreeType](tests/ink.py) renders at integer sizes 10–24 px with a fixed origin, three Gaussian blurs and three cutoffs. Reject any newly failed condition and require fewer I/l and period failures per weight. At threshold 128, 37 adjacent pairs per size also face a spacing check. This grid informed the design. Added ink can compete with white space.
- [Chromium](tests/contextual.py) renders WOFF2 at eight fractional sizes. It compares each decimal with an equal-width space in the same string after three blurs and three cutoffs. A failure means both masks are identical. The blank is a measurement control. It differs from deleting a point and closing the gap. Require a net improvement on synthetic strings in each weight and no worse total for any individual incident string. This grid also informed the decision to adopt the rounded period in 0.102. It is a regression test, not a blind evaluation.
- [Layout](tests/browser.py) exercises Chromium, Firefox and WebKit at four sizes, two widths and two weights. Reject any new overflow or layout change. Deliberately clip a synthetic order dialog and verify detection and recovery at 14, 21 and 28 pt. Inspired by [VA CPRS release notes](https://www.va.gov/vdl/documents/Clinical/Comp_Patient_Recrd_Sys_\(CPRS\)/or_3_0_629_rn.pdf).
- [Examples](tests/examples.py) checks desktop and mobile layouts, the threshold control, PDF text and face names, and DOCX style references. It regenerates screenshots and example documents. Actual Word rendering and physical printing remain untested.

[Machine-readable reports and checksums](artifacts) include browser and renderer versions. Rendering can differ across machines. Report regressions even when an aggregate score improves. To add a case, follow [the evidence rules](tests/SOURCES.md). The 82 fixtures are layout and shaping controls. The decimal-specific Chromium test uses four of these strings. The FreeType explorer includes all 82. The fixture set was curated from an existing research archive and has not had an independent clinical audit.

## Provenance and licensing

The original project code and documentation use the [MIT license](LICENSE). Font files use the [SIL Open Font License 1.1](fonts/OFL.txt). Keep the font license and copyright notices with redistributions. The changed family is named Hippocratic. Original upstream fonts are retained for comparison only.

[Upstream project](https://github.com/liberationfonts/liberation-fonts) · [Releases](https://github.com/liberationfonts/liberation-fonts/releases). The bundled files came from the Homebrew font-liberation package, archive `liberation-fonts-ttf-2.1.5.tar.gz`, SHA-256 `7191c669bf38899f73a2094ed00f7b800553364f90e2637010a69c0e268f25d0`. The generator keeps existing kerning and original component outlines for accented and other composite glyphs. Only replacement outlines lack the original manual hinting. Check your actual rendering engine before pilot use.
