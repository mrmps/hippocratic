# Hippocratic

Two experimental Inter derivatives for studying how people and machines distinguish similar characters in clinical text. The fonts are for research and evaluation. No clinician study has established a reduction in reading errors.

[Download Compact 0.501](public/compact/HippocraticResearch.zip) · [Original 0.500](public/HippocraticResearch.zip) · [Font license](public/OFL.txt)

![Hippocratic Compact in regular and bold](public/compact/specimen.png)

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

## Inspect the study

Run `npm ci` and `npm run dev`. Open [Research](http://127.0.0.1:3421/) or [Compact](http://127.0.0.1:3421/replication/). Use `npm run build` for a standalone export in `out/` hosted at the root of a domain. The comparison uses the bundled fonts. The live Arial column uses locally available fonts. Pre-rendered Arial crops use macOS Arial. No Arial font files are distributed.

Each results.json contains reader outputs, ground truth, alternatives and paths relative to its own trial directory. Scoring strips outer whitespace then requires an exact match. Blanks count as errors. The inputs are isolated crops, not full scenes. Tesseract 5.5.3 uses English single-line mode at 16, 12, 11 bold and 10 pixels with increasing blur. Qwen3.5 0.8B and 2B use 12px crops resized to fit a 256 × 64 canvas. The extra Compact 10px readings are exploratory, collected after the primary analysis and excluded from it.

## Verify or replay

Use Python 3.12, Pillow 13.0.0, NumPy 2.5.5 and fontTools 4.69.1 with Brotli. The audit verifies the frozen panel, model output coverage, image hashes and zipped webfonts, then rebuilds both summaries. For browser checks install Playwright with Chromium and WebKit, then run the last command with the local server running.

```sh
python benchmark/audit.py
TRIAL=compact python benchmark/audit.py
python benchmark/check_site.py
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

## Use and feedback

Each archive includes static regular and bold TTF and WOFF2 fonts for Latin text. Install the TTF files for desktop evaluation or self-host WOFF2 for web experiments. Check glyph coverage, clipping, fallback and print output before relying on a layout. Keep the included SIL Open Font License with redistributed fonts. Project code uses the [MIT license](LICENSE). Arene theme terms are in [app/arene/LICENSE](app/arene/LICENSE).

For reproducible reports include the trial, browser, operating system, size and a fictional example. Never submit patient data or screenshots of patient records.
