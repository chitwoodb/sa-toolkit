# neca-mlu-2015

- Book: NECA Manual of Labor Units, 2015-2016 Edition (National Electrical Contractors Association). Brad's licensed copy (MLU_2015-16.pdf, 426 pages).
- Extracted 2026-11-27 from the PDF text layer (`pdftotext -layout`), parsed by `build/parse.py`, loaded by `build/build_db.py`.
- 13,705 units in 14 sections; notes for the introduction (labor adjustments) and every section's scope, exclusions and application rules.
- Columns: normal up to 10 ft above a smooth hard floor; difficult up to 12 ft; very_difficult up to 20 ft; above 20 ft increase in proportion.
- Units: E each; C per 100 (items or linear feet); M per 1,000 linear feet; LF, FT, SF, CY as printed.
- New work only. Not included (per the book): supervision, conduit fasteners and anchors (priced from Section 2 support units), terminations into existing gear, cutting/coring, testing beyond continuity, remodel conditions.
- Quirks: long table headings include the notes printed with the table; two rows whose description sat on the line above were loaded with that text as the item. Every row carries its page for checking.
