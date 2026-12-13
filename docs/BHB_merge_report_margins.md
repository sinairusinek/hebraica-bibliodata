# BHB old-TSV vs new-XML merge report

- old TSV pre-1800: **10,787**
- new XML pre-1800: **10,774**
- in both: **10,767**  ·  old-only: **20**  ·  new-only: **7**

## NLI copy linkage
- 18-digit MMS id present: **8,862 / 10,774** (82.3%)
- 035(NLI) vs 991$k disagree: **1** ['313435']

## Content change ($a vs $a, normalised — un-flattening NOT counted)

| field | identical | changed | gained | lost |
|---|--:|--:|--:|--:|
| 245a | 6,212 | 4,555 | 0 | 0 |
| 130 | 6,280 | 4,484 | 2 | 1 |
| 100 | 7,403 | 3,358 | 0 | 6 |
| 250 | 10,767 | 0 | 0 | 0 |
| 690 | 10,733 | 34 | 0 | 0 |
| 901 | 10,767 | 0 | 0 | 0 |

## Imprint-name migration (relabelling hazard)
- new **260$b** equals old **260$f** (manufacturer→publisher slot): **10,333**
- new 260$b equals old 260$b: **304**
- other/unclear: **30**
- ⇒ a naive `260b→260b` merge would relabel printers as publishers. Map old **260f** to the printer slot.

## Where does enrichment live? (TSV controlled cols vs XML)

If these are identical, the controlled/normalised values came from NLI, not from project hand-curation stored in the TSV.

| controlled col | TSV populated | identical to XML | TSV-only value | XML-only value | differ |
|---|--:|--:|--:|--:|--:|
| 951 | 10,766 | 10,763 | 0 | 0 | 3 |
| 922 | 20 | 20 | 0 | 0 | 0 |
| 923 | 504 | 504 | 0 | 0 | 0 |

_Detailed change rows: `BHB/field_changes.tsv` (12,438 rows)_