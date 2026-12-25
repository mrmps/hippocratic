# Hippocratic Fonts

[Read the illustrated paper](paper/Hippocratic.pdf) · [Download Hippocratic Label 0.105](paper/HippocraticLabel.zip) · [203 dpi bottle and chart](paper/bottles-203.png) · [300 dpi bottle and chart](paper/bottles-300.png)

## Can you still see the decimal?

Both columns show the same input. Start with the first two rows. The second row simulates a photocopy of the first.

![Matched print simulations of .10 MG/DAY, 1.7 MMOL/L and 31.4](paper/examples.png)

**Hippocratic Label 0.105** restores the letterforms and spacing of Hippocratic 0.103. The oversized 0.104 decimal passed every isolation check but overwhelmed the surrounding text. The revised point is 280 × 320 font units, down from 600 × 600. [Compare the designs at 12, 16 and 28 px](paper/revision.png).

Across five report excerpts, the new design passed 165 of 225 screen checks and 177 of 210 print checks. Arial passed 120 and 176 respectively. Ink spread remains a weak spot, and two print samples extend past 16 mm. We tuned the design on these conditions. Pixel tests cannot establish whether people read a whole field correctly.

[Screen data](paper/screen.csv) · [Print data](paper/print.csv) · [Unit collisions](paper/units.csv) · [Additional screen](paper/validation.csv) · [Additional print](paper/validation-print.csv) · [Earlier fixed-width search](experiments/decimal/results.csv)

## Hippocratic 0.103

[Compare a case on bottles and charts](https://pastel-pulsar-kq2h.here.now/cases.html) · [Try the dashboard](https://pastel-pulsar-kq2h.here.now/) · [Download 0.103](release/Hippocratic.zip) · [Browse cases](https://pastel-pulsar-kq2h.here.now/gallery.html) · [Try the setting](https://pastel-pulsar-kq2h.here.now/lab/index.html)

Hippocratic is an experimental typeface for small labels and crowded screens. It starts with Liberation Sans, adds bars to capital I, and gives the decimal point more ink. One optional OpenType setting underlines the number next to a recognized unit.

![Three simulated 6 pt labels at 203 dpi. From left to right, Arial, Hippocratic, then Hippocratic with quantity underlining enabled.](bottles/203.png)

**Look at the dot before 10.** All three vials show the same text. From left to right, the dose line uses Arial, Hippocratic, and Hippocratic with **Underline quantities** enabled. The label uses deliberately unsafe notation from [a pump programming report](https://api.fda.gov/device/event.json?search=mdr_report_key:648844). These are 3D renderings of sample vials. [Compare at 300 dpi](bottles/300.png).

## Use the font

Unzip the [font kit](release/Hippocratic.zip). It contains Regular and Bold in TTF and WOFF2, CSS, installation notes and the font license. The older [fonts/](fonts/) directory holds the frozen 0.102 comparison baseline.

**Desktop** — Replace earlier versions, install both TTFs and restart your application. In an application with OpenType controls, select Hippocratic and choose **Stylistic Set 1** or **Underline quantities**. Marking is off by default.

**Web** — Serve the extracted files together. Add the setting only where you want it.

```html
<link rel="stylesheet" href="/fonts/hippocratic.css">
<style>
  .specimen { font-family: Hippocratic, Arial, sans-serif; }
</style>

<p class="specimen">Propranolol20mg</p>
<p class="specimen hippocratic-quantities">Propranolol20mg</p>
```

The second line sets `font-feature-settings: "ss01" 1`. Remove the class to switch it off. No JavaScript is required. In the [live example](https://pastel-pulsar-kq2h.here.now/lab/index.html), delete the final **g** and type it again. Watch where the underline begins. In a [reported misread](https://ismpcanada.ca/bulletin/improve-medication-information/), the last letter of the drug name looked like a leading 1.

The font recognizes mg, g, mL, mcg, mmol, IU, U, unit and units with ASCII case variants and up to one ordinary space. It follows digits across periods, commas, hyphens and slashes. It preserves the original characters, including missing zeros. It can mark unrelated measurements, match only part of a spaced range or fail across formatting boundaries. A hidden unit may still trigger an underline.

**Research preview.** A line signals a pattern match. It cannot validate a dose, recover clipped text or show that a reader understood it. Clinical benefit and physical printer performance remain unverified. Use fictional data only.

## What the tests show

| Experiment | Reference result | What it measures |
| --- | --- | --- |
| [Shaping](lab/check.py) | 2,442 checks across two weights | Marked characters, unchanged advances and default rendering |
| [Cramped screens](https://pastel-pulsar-kq2h.here.now/lab/screen.png) | 702 of 702 visible numbers passed the ink test. Another 18 were cropped. | 10–14 px, two contrasts, three cell widths and three display scales in Chromium |
| [Thermal labels](https://pastel-pulsar-kq2h.here.now/lab/print.png) | 41 of 48 isolated decimals with marking on or off. Arial isolated 44 but lost four entirely. | Two examples at 5–8 pt, 203 and 300 dpi, clean, ink spread and photocopy simulations |
| [Case gallery](https://pastel-pulsar-kq2h.here.now/gallery.html) | 125 source-linked comparisons and 153 synthetic probes | Compare the settings at the same size, open the source, and inspect reconstructions separately |
| [Pixel explorer](https://pastel-pulsar-kq2h.here.now/comparison/index.html) | 11 faces on the hosted build | Base design with marking off. A one-pixel difference is a weak pass. |

The [case picker](https://pastel-pulsar-kq2h.here.now/cases.html) starts with 20 underline candidates. Change either the selected case or the text within a pair. The same string appears in both columns. Some cases are reconstructions and multiple examples can come from the same incident. The separate pixel explorer retains the original 117 source-linked fixtures for reproducibility.

The [scene index](compare/scenes.py) checks the actual displayed strings in HarfBuzz. A candidate needs a plausible quantity or boundary confusion and a glyph change in at least one string. Unrelated product choices, obscured screens and duplicate excerpts stay in the archive. **Reported misreads** includes 29 pairs, 13 of which use reported wording directly. [Eight additions](compare/additions.json) preserve their sources and the distinction between reading, entry and administration. The browser projects one-bit text onto the vial. DPI applies to the central line only. Text starts at 6 pt and any reduction to fit is shown.

### Measure reading errors

Open the [timed reading check](https://pastel-pulsar-kq2h.here.now/cases.html?trial=1) before browsing the pairs. It uses ten report-derived pairs where both sides activate marking and fit the short-text limit. Each pair appears once. The page randomizes the displayed side and assigns bottle or chart and marking on or off in shuffled blocks. Each sample is visible for 1.5 seconds. The chart uses 12 px and the bottle uses a 203 dpi simulation. The treatment can be seen, but no reference answer is shown. No text is uploaded. A local download records condition, case, side, timing and outcome.

Look first for **pair swaps** divided by scored trials in each setting. Those are exact transcriptions of the competing string. Also check all misses, including blanks, case differences and typing errors. A trial interrupted by focus loss or excessive display delay is excluded. A single session cannot establish a benefit. For a comparative study, randomize across readers, balance items across conditions and analyze each medium separately with uncertainty for both readers and items. Real print, real EHR integration and clinical outcomes remain untested.

## Rebuild the dashboard

Use Python 3.12 and Node with npm. Run from the repository root.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium firefox webkit
npm ci --prefix compare --ignore-scripts
python verify.py
python lab/build.py
python lab/screen.py
python lab/print.py
python lab/check.py
python compare/build.py
python compare/check.py
python compare/scene_check.py
python -m http.server 8147 --bind 127.0.0.1 --directory dist/explorer
```

Open [the local dashboard](http://127.0.0.1:8147/). For a font-only rebuild, run `python lab/build.py` using the checked-in baseline. It writes the kit to `release/` and its contents to `dist/lab/`. CI saves screenshots and JSON reports.

The pixel explorer builds with eight open faces by default. On macOS, use `python compare/build.py --desktop /System/Library/Fonts/Supplemental` to include local Arial, Verdana and Tahoma. Their font binaries stay local. The gallery labels the fallback if Arial is unavailable.

### Regenerate the research paper

After the dashboard build, run `paper/build.sh` from the repository root in the activated environment. This rebuilds the Label font, licensed ZIP, result tables, bottle renderings and PDF under `paper/`. Rerun `python compare/build.py` to copy the updated figures into the dashboard. The paper automatically includes locally available macOS Arial, Verdana and Tahoma. Other platforms may have fewer references and different rasterization. The saved report uses Chromium 161 on macOS. The font hashes are in the screen CSV.

### Re-render the bottles

The dashboard uses the checked-in [203 dpi](bottles/203.png) and [300 dpi](bottles/300.png) images. To regenerate them after a font change, build the kit first. Install Blender and provide a local Arial TTF via the `ARIAL` environment variable if it is outside the macOS supplemental fonts directory.

```sh
python bottles/labels.py
blender -b -t 10 -P bottles/render.py
BLANK=1 python bottles/labels.py
BLANK=1 blender -b -t 10 -P bottles/render.py
```

The renderer wraps one-bit label textures around 20 mm vials. Only the 6 pt quantity line changes between faces. Camera position, lighting and image scaling can affect apparent contrast. Use the flat print samples for pixel comparisons.

## Where to work

- **New font behavior** lives in [lab/build.py](lab/build.py). Extend the positive and negative examples in [lab/check.py](lab/check.py), then check the screen and print reports for regressions.
- **Cases** follow the [evidence guide](tests/SOURCES.md). Keep original wording, reconstructions and synthetic stress cases separate. The [MAUDE pipeline](maude/) records archive coverage and review limits.
- **Previous experiments** live in [experiments/](experiments/). These include the early decimal search, [synthetic checksum font](experiments/compute/), [field compatibility probe](experiments/field/) and [shaping models](experiments/split.tla.ts). They are archived prototypes outside the current build.
- **Baseline evidence** includes [machine-readable results](artifacts/), a [chart and label demo](examples/index.html), [PDF](examples/comparison.pdf) and [Word document](examples/handoff.docx).

<details>
<summary>0.102 baseline measurements and remaining failures</summary>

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

</details>

## Provenance and licensing

The original project code and documentation use the [MIT license](LICENSE). Font files use the [SIL Open Font License 1.1](fonts/OFL.txt). Keep the font license and copyright notices with redistributions. The changed family is named Hippocratic. Original upstream fonts are retained for comparison only.

[Upstream project](https://github.com/liberationfonts/liberation-fonts) · [Releases](https://github.com/liberationfonts/liberation-fonts/releases). The bundled files came from the Homebrew font-liberation package, archive `liberation-fonts-ttf-2.1.5.tar.gz`, SHA-256 `7191c669bf38899f73a2094ed00f7b800553364f90e2637010a69c0e268f25d0`. The generator keeps existing kerning and original component outlines for accented and other composite glyphs. Only replacement outlines lack the original manual hinting. Check your actual rendering engine before pilot use.
