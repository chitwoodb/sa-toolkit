# sa-toolkit (private)

Source Automation estimating tools and reference data. **Private:** contains licensed reference data from purchased books. Do not make public or share outside SA.

## labor-units/
Purchased labor-unit books turned into SQLite databases that follow one schema, so quotes can be built from any of them and the books can be scored against actual job hours.

```
labor-units/
  schema.sql                  common schema every book follows
  tools/labor_units.py        lookup, takeoff, compare, log, score (Python 3 stdlib only)
  books/
    neca-mlu-2015/            NECA Manual of Labor Units 2015-16 (13,705 units)
    _template/BOOK.md         steps to add the next book
  comparisons/
    takeoffs/<JOB>_<name>.csv one takeoff per quoted job, with a unit-id column per book
    log.csv                   per job, per book: estimate, quoted, actual (from WorkflowMax)
```

### Everyday use
```
T=labor-units/tools/labor_units.py
python3 $T books
python3 $T search emt 3/4 --section 2
python3 $T notes 2
python3 $T compare labor-units/comparisons/takeoffs/Q260098_great-dane-door-circuit.csv --factor 1.25 --log Q260098 --desc "..."
python3 $T quoted Q260098 32
python3 $T actual Q260098 26 --source "WFM JO26xxxx"
python3 $T score
```
Columns: normal / difficult / very_difficult (NECA: 10 / 12 / 20 ft). Quantities are physical (feet or pieces); each book's `unit_divisor` handles per-100 and per-1,000 units.

### Book vs book, every job
1. Each quote with field work gets a takeoff CSV in `comparisons/takeoffs/` with one id column per installed book.
2. `compare --factor F --log JOB` writes each book's estimate (same SA factor and allowances for every book) to `log.csv`.
3. `quoted JOB H` records what we actually quoted; `actual JOB H` records field man-hours from WorkflowMax when the job closes.
4. `score` shows, job by job and overall, which book lands closer to actual.
