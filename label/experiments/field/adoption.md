# Hippocratic Sans field plan

**Ship a research overlay for a single period in explicitly scoped, period-decimal numeric fields.** Retain installed Arial, regular, as the first measurable baseline. Use Segoe UI on a licensed Windows workstation as the next design target. A generic fallback should fail eligibility for comparative trials. Do not override clinical applications globally. Comma decimals, thousands separators, bold styles, prose and free-text orders are out of scope.

## Where to pilot

| Partner or surface | Verified baseline | Specific request |
|---|---|---|
| US outpatient pharmacy, print simulation | The [USP text hosted by the US Access Board](https://www.access-board.gov/rx/pharma-convention.html) gives 11 pt Arial as one example for critical label information. Actual practices vary. | Print synthetic matched labels on the pharmacy's printer. Compare against the real template and a larger incumbent-font control. Document printer resolution, stock and actual x-height. |
| Alberta Connect Care clinical builder team | [Documentation](https://builder.connect-care.ca/norms/build-style/documentation-style-guide) specifies Segoe UI 11 pt, with 9 pt permitted for detailed tables. [SmartLinks](https://builders.connect-care.ca/norms/build-style/documentation-style-guide/smartlink-style-guide) explicitly prohibit changing the font and size. | Request a nonclinical replica of one numeric table with real display settings. Retain current SmartLinks. Obtain governance approval for any typography change. |
| Epic Hyperdrive | [Epic provides a web developer test harness](https://open.epic.com/Hyperdrive/Hyperdrive) for embedded websites in an iframe or embedded window. The documentation does not establish a universal Epic font or allow restyling native workflows. | Compare the two renderings in an owned synthetic embedded page on Windows before proposing any native integration. |
| Royal Cornwall Hospitals NHS Trust | [Communication guidance](https://doclibrary-rcht.cornwall.nhs.uk/DocumentsLibrary/RoyalCornwallHospitalsTrust/ChiefExecutive/Templates/AQuickGuideToOurBrandingGuidelines.pdf) names Arial and a 12 pt minimum for documents. This evidence covers letters, not inpatient medication screens. | Evaluate simulated patient letters separately with the trust's communication and accessibility teams. |

**Pitch for a hospital simulation lead.** Can we compare one redesigned decimal point against your current numeric fields in a training environment? We use synthetic values, measure transcription errors and time, and return every changed layout. Nothing goes into production.

## Reproducible screening

Open [probe.html](probe.html) alongside the project’s out directory. Reproduce with `../.venv/bin/python verify.py` from field. Collect the downloaded report at 100%, 125%, 150% and 200% Windows scaling, including remote desktop where relevant. Record host font version manually. This local [report](report.json) shows zero width or height changes among 106 strings per size at Arial 11 and 12 pt in Chromium on macOS. Segoe UI was unavailable. Font loading and unchanged dimensions do not prove glyph selection or readability. Confirm actual font use in developer tools, inspect for clipping and capture physical printouts. Repeat with the site’s real cell constraints and its actual styles. A font file named Arial or Segoe UI can differ between systems.

## What counts as progress

- Use a [glance experiment](https://ctl.mit.edu/publications/great-typography-bake-comparing-legibility-glance) to screen candidates. Then freeze the design. Pre-register a second experiment with clinicians on new values, new readers and the actual target workflow. Include integer controls to catch invented points, fractional controls and distraction tasks. Compare fixed exposure and self-paced reading separately.
- Primary end point for the decimal pilot is an exactly tenfold high or low numeric transcription, per eligible trial. Report zero-valued strings separately, other magnitudes, omissions, extra decimal points, overall exact strings and time. Preserve typed strings to distinguish formatting and numerical errors. [Thimbleby and Cairns](https://pmc.ncbi.nlm.nih.gov/articles/PMC2935596/) discuss tenfold errors and input systems. Record the stimulus, raw response and parsed value separately so parser failures do not get attributed to typography.
- Counterbalance condition order across participants, randomize within equivalent case sets, avoid repeating a value for one reader, and account for both reader and item clustering. Estimate event rates and variance in a pilot before powering the main trial. Require an advantage over the incumbent with predeclared uncertainty bounds and tolerances for novel errors, speed and layout. No patient outcome claim follows from synthetic success.
- [Zurich’s syringe study](https://qualitysafety.bmj.com/content/32/1/26) observed 8/150 versus 1/150 errors in a Tall Man lettering simulation. A [42-hospital time series](https://pubmed.ncbi.nlm.nih.gov/26534995) found no significant change in potential drug-name errors. Neither study estimates decimal effects. Verify actual exposure to each treatment in a prospective pilot.

## Search limits

Context CLI 2.1.4 search exposes no swarm flag. Its schema rejected a Boolean swarm parameter during a dry run. Six parallel searches with highlights ran instead. Additional primary-source reads reused locally cached Context output. The UTMB policy read lacked usable content. No inference about a US-wide Epic default relies on it.
