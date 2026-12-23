# Hippocratic

A clinical typeface experiment for software that already fits its text tightly. Version 0.102 changes just two glyphs in Liberation Sans 2.1.5. Short horizontal bars distinguish capital I from lowercase l. A compact period with rounded corners gives a faint decimal more ink. The build rejects tall, narrow, or off-center dots. Both changes apply everywhere, including ordinary prose.

[Try the comparison](https://pastel-pulsar-kq2h.here.now/) · [Download the font kit](fonts/Hippocratic.zip) · [Print specimen](examples/comparison.pdf) · [Word sample](examples/handoff.docx) · [Evidence index](tests/SOURCES.md) · [Device reports](maude/README.md)

![Same synthetic medication list, results and specimen label in two typefaces](artifacts/demo-1280.png)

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

The [107-specimen experiment](maude/results.json) compares raster masks over 13,482 conditions. Hippocratic fails 1,465, down from 1,635 with Liberation Sans. Eleven specimens improve and 96 tie. No condition passes the baseline and then fails with Hippocratic. These counts overlap the smaller tests above.

Of the 1,465 remaining failures, 1,443 involve simulated blur. The 22 without blur all occur in the same 72 px crop of two metoprolol formulations. Pixels outside the field cannot be recovered by a typeface. The unmodified cropping test stays in the report.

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

Run `python tests/browser.py --arial` separately on a machine with Arial and Arial Bold installed. The local face must load. A mismatch fails the audit. No Microsoft fonts are bundled.

- [Shaping](tests/shaping.py) compares both shipped formats with the source outlines, coverage and advance widths. HarfBuzz compares glyph IDs, clusters, positions and advances for printable ASCII pairs, 10,000 decimal strings and the source fixtures, with kerning on and off.
- [FreeType](tests/ink.py) renders at integer sizes 10–24 px with a fixed origin, three Gaussian blurs and three cutoffs. Reject any newly failed condition and require fewer I/l and period failures per weight. At threshold 128, 37 adjacent pairs per size also face a spacing check. This grid informed the design. Added ink can compete with white space.
- [Chromium](tests/contextual.py) renders WOFF2 at eight fractional sizes. It compares each decimal with an equal-width space in the same string after three blurs and three cutoffs. A failure means both masks are identical. The blank is a measurement control. It differs from deleting a point and closing the gap. Require a net improvement on synthetic strings in each weight and no worse total for any individual incident string. This grid also informed the decision to adopt the rounded period in 0.102. It is a regression test, not a blind evaluation.
- [Layout](tests/browser.py) exercises Chromium, Firefox and WebKit at four sizes, two widths and two weights. Reject any new overflow or layout change. Deliberately clip a synthetic order dialog and verify detection and recovery at 14, 21 and 28 pt. Inspired by [VA CPRS release notes](https://www.va.gov/vdl/documents/Clinical/Comp_Patient_Recrd_Sys_\(CPRS\)/or_3_0_629_rn.pdf).
- [Examples](tests/examples.py) checks desktop and mobile layouts, the threshold control, PDF text and face names, and DOCX style references. It regenerates screenshots and example documents. Actual Word rendering and physical printing remain untested.

[Machine-readable reports and checksums](artifacts) include browser and renderer versions. Rendering can differ across machines. Report regressions even when an aggregate score improves. To add a case, follow [the evidence rules](tests/SOURCES.md). The 82 fixtures are layout and shaping controls. Only the four decimal strings have incident-specific pixel results. The fixture set was curated from an existing research archive and has not had an independent clinical audit.

## Provenance and licensing

The original project code and documentation use the [MIT license](LICENSE). Font files use the [SIL Open Font License 1.1](fonts/OFL.txt). Keep the font license and copyright notices with redistributions. The changed family is named Hippocratic. Original upstream fonts are retained for comparison only.

[Upstream project](https://github.com/liberationfonts/liberation-fonts) · [Releases](https://github.com/liberationfonts/liberation-fonts/releases). The bundled files came from the Homebrew font-liberation package, archive `liberation-fonts-ttf-2.1.5.tar.gz`, SHA-256 `7191c669bf38899f73a2094ed00f7b800553364f90e2637010a69c0e268f25d0`. The generator keeps existing kerning and original component outlines for accented and other composite glyphs. Only replacement outlines lack the original manual hinting. Check your actual rendering engine before pilot use.
