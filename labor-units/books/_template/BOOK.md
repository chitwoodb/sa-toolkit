# Adding a new labor-unit book

1. Folder: `labor-units/books/<publisher>-<title>-<year>/` (lowercase, dashes). That name is the book id used everywhere.
2. Put the extraction scripts in `build/` and the outputs in `data/`: `units.sqlite` (must match `../../schema.sql`) and `units.csv`.
3. Map the book's condition columns onto `normal` / `difficult` / `very_difficult` and write the mapping in `meta.columns`
   (e.g. a single-column book fills `normal` only; the tools fall back to `normal` when a column is NULL).
4. Set `unit_divisor` for every row so quantities stay physical (feet or pieces) in every book.
5. Load each section's scope / not-included text into `notes`, intro and general adjustments as section 0.
6. Check: `labor_units.py --book <id> books|sections|search ...`, then spot-check 25 random rows against the printed book.
7. Add a `<id>` column to the takeoffs in `comparisons/takeoffs/` (unit id for each line) and re-run `compare ... --log JOB`
   so every logged job gets an estimate from the new book.
8. Fill in `BOOK.md` for the book (source, edition, extraction method, known parsing quirks).
