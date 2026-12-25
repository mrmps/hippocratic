# Reading the regression fixtures

[cases.json](cases.json) contains 82 hand-selected pairs from 42 public sources. Each row links to its own source. These are typesetting probes. **Do not use the examples as medication instructions.** Some strings deliberately reproduce unsafe notation.

The two strings are comparison targets. Their order does not identify the intended treatment, the direction of an error or an approved spelling. The strings isolate relevant tokens from reports and sometimes normalize spacing, capitalization or units. They do not reproduce the original pixels. No patient records are included.

| Evidence | Pairs | What the source supports |
| --- | ---: | --- |
| `incident` | 57 | A described event or intercepted error. Some involve handwriting, speech, packaging or selection. |
| `report` | 21 | Reports of confusion between products, without relying on the direction or mechanism of a particular event. |
| `policy` | 4 | Historical hospital spelling or display examples. Preserve each institution’s supplied capitals. |

These counts describe fixtures, not independent incidents. Sources can overlap. They include both primary accounts and secondary safety bulletins. No event establishes that a typeface caused the error or would have prevented it.

## How to audit a pair

- **Decimal visibility.** [ISMP Canada’s 2014 bulletin](https://ismpcanada.ca/wp-content/uploads/ISMPCSB2014-9_NewStrengthHYDROmorph-1.pdf) describes a faxed strength. The benchmark compares the short numerical strings with and without the point. It cannot reproduce the original fax degradation.
- **Character boundaries.** [ISMP Canada’s information display bulletin](https://ismpcanada.ca/bulletin/improve-medication-information/) documents a drug and dose running together. Three additional [handwriting cases](https://pmc.ncbi.nlm.nih.gov/articles/PMC5614409/) use reconstructed typed labels with normal spacing. These check whether the digital layout introduces ambiguity.
- **Symbols and abbreviations.** [Pennsylvania’s safety advisory](https://patientsafety.pa.gov/ADVISORIES/Pages/200503_19.aspx) documents unit, frequency and comparison-sign errors. A renderer should preserve the supplied character, even when an editor would recommend rewriting it.
- **Names and formulations.** [The UK regulator](https://www.gov.uk/drug-safety-update/drug-name-confusion-reminder-to-be-vigilant-for-potential-errors) and [Pennsylvania’s insulin advisory](https://patientsafety.pa.gov/ADVISORIES/Pages/200412_07.aspx) identify reported pairs. These are useful controls for distinguishing products with similar prefixes or endings. A font cannot repair a wrong selection.
- **Case preservation.** Compare Appendix A of the [North Shore list](https://www.northwell.edu/sites/northwell.edu/files/d7/LASA%202016.NSUH_.pdf) with the [Stony Brook table](https://www.stonybrookmedicine.edu/sites/default/files/2017lasa_002.pdf). Each uses a different pattern of capitals for hydralazine.

## Adding evidence

Add one object with two distinct nonempty strings (`a`, `b`), the original public `source` URL, a `kind` describing the visual feature, an `evidence` value above and an independently worded `note`. Describe any reconstruction and flag nonvisual causes. Keep synthetic variations separate from documented cases. Never add patient identifiers, screenshots of live charts or copied incident narratives.
