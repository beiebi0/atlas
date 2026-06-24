# Known Data Quality Issues

Tracked issues from spot-checking the knowledge graph. Review and fix in future iterations.

## Future work

- **Expand entity coverage from UNESCO World Heritage List** — ~1,200 cultural/natural sites with well-structured data. UNESCO provides a public API and Wikidata has `P757` (World Heritage Site ID) for cross-referencing. This would significantly improve coverage, especially for under-represented regions (Africa, Pacific, Central Asia).

## Year data

- **Wikidata inception dates are unreliable for monuments.** Many return restoration dates, UNESCO inscription dates, or reconstruction dates instead of original construction dates. The verification script now keeps the proposed (curated) year when the Wikidata year differs by >50 years.
- **Chartres Cathedral**: Wikidata returned 1830 (restoration), actual construction ~1194-1220.
- **Hagia Sophia**: Wikidata says 532 (construction start), commonly cited as 537 (completion). Both valid.
- **Mont-Saint-Michel**: Wikidata returned 1928, actual founding 966 CE.
- **Canterbury Cathedral**: Wikidata returned 597 (original founding), current Gothic structure from 1070+.
- **Westminster Abbey**: Wikidata returned 901, current structure from 1245.
- **General pattern**: Sites with multiple construction phases often get the wrong date from Wikidata P571. Need manual review for all entities flagged with YEAR_MAJOR_DIFF.

## Wikidata relationship errors

- **Leaning Tower of Pisa → architect: Diotisalvi**: Likely wrong — Diotisalvi designed the nearby Baptistery, not the tower. Wikidata attribution error.
- **Acrocorinth → architectural_style: Byzantine architecture**: The site had Byzantine-era fortifications but is primarily Classical Greek. Wikidata overly broad classification.

## Thread granularity

- **"Christian architecture" thread is too broad** — connects 58+ entities, making thread-neighbor traversal noisy. Consider splitting into sub-threads: "Romanesque", "Gothic", "Byzantine churches", "Orthodox", etc.
- **"Buddhist art" has the same issue** — connects entities across very different traditions (Theravada, Mahayana, Tibetan).
- Future: auto-generate finer threads from the `architectural_style` relationships in Wikidata.

## QID coverage

- **~19 entities** still have unverified/wrong QIDs after two rounds of SPARQL fixes. These are mostly lesser-known sites where Wikidata's English label doesn't match our proposed label.
- **106 label mismatches** remaining — most are minor naming differences (accents, transliteration), ~19 are actually wrong QIDs.

## Civilization labels

- Labels are editorially chosen and not from Wikidata. Some are inconsistent:
  - "Northern Wei (China)" vs "Tang (China)" vs "Ming (China)" — the "(China)" suffix is inconsistent with "Byzantine" (no country suffix).
  - Some sites span multiple civilizations (e.g., Ephesus: Greek → Roman → Byzantine).
- Future: standardize civilization taxonomy.

## Relationship coverage

- Only 66% of entities have Wikidata relationships (architect, style, etc.). Coverage is patchy for non-European sites.
- `influenced_by` (P737) has only 3 edges — this property is rarely used on Wikidata for monuments.
- `heritage_designation` and `part_of` are pulled but not used as graph edges (metadata only).
