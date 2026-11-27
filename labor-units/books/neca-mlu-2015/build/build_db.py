"""Build neca_mlu_2015.sqlite from units.csv + section notes pulled from the text."""
import csv, re, sqlite3, sys

txt = open(sys.argv[1], encoding='utf-8', errors='replace').read().split('\n')
db = sqlite3.connect(sys.argv[2])
db.executescript("""
DROP TABLE IF EXISTS units; DROP TABLE IF EXISTS notes; DROP TABLE IF EXISTS units_fts; DROP TABLE IF EXISTS meta;
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE units(id INTEGER PRIMARY KEY, section_no INT, section TEXT, heading TEXT, item TEXT,
  normal REAL, difficult REAL, very_difficult REAL, unit TEXT, unit_divisor REAL, revised INT, page TEXT);
CREATE TABLE notes(id INTEGER PRIMARY KEY, section_no INT, title TEXT, body TEXT);
CREATE INDEX units_sec ON units(section_no);
""")
rows = list(csv.DictReader(open(sys.argv[3])))
def f(v): return float(v) if v not in ('', None) else None
DIVS = {"E": 1, "C": 100, "M": 1000, "LF": 1, "FT": 1, "SF": 1, "CY": 1}
db.executemany("INSERT INTO units VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
    [(int(r['id']), int(r['section_no']), r['section'], r['heading'], r['item'], f(r['normal']),
      f(r['difficult']), f(r['very_difficult']), r['unit'], DIVS.get(r['unit'], 1), 1 if r['revised'] == 'True' else 0, r['page']) for r in rows])

# notes: introduction + each section's general information block
starts = [i for i, l in enumerate(txt) if re.match(r'^\s*SECTION\s+\d+\s*$', l)]
def clean(block):
    out = []
    for l in block:
        if re.search(r'©|NECA Manual of Labor Units|^\s*\d{4}-\d{4} Edition', l): continue
        out.append(l.rstrip())
    s = '\n'.join(out)
    return re.sub(r'\n{3,}', '\n\n', s).strip()
intro_start = next(i for i, l in enumerate(txt) if 'INTRODUCTION TO THE MANUAL OF LABOR UNITS' in l)
db.execute("INSERT INTO notes(section_no,title,body) VALUES (0,'Introduction, scope, labor units defined and labor adjustments',?)",
           (clean(txt[intro_start:starts[0]]),))
for s in starts:
    n = int(re.search(r'\d+', txt[s]).group())
    end = next(i for i in range(s, len(txt)) if 'Table of Contents' in txt[i])
    title = ' '.join(t.strip() for t in txt[s+1:s+3] if t.strip())
    db.execute("INSERT INTO notes(section_no,title,body) VALUES (?,?,?)", (n, title, clean(txt[s:end])))
for k, v in {
    'book': 'neca-mlu-2015',
    'title': 'NECA Manual of Labor Units 2015-2016',
    'source': 'NECA Manual of Labor Units 2015-2016 Edition (Brad Chitwood licensed copy, MLU_2015-16.pdf)',
    'unit_codes': 'E = each; C = per 100 items or per 100 linear ft; M = per 1,000 linear ft; LF = per linear ft; FT/SF/CY as stated',
    'columns': 'normal = up to 10 ft above smooth hard floor; difficult = up to 12 ft; very_difficult = up to 20 ft. All values are man-hours.',
    'built': '2026-11-27', 'rows': str(len(rows)),
    'use': 'Private to Source Automation. Licensed reference data; do not publish or share outside SA.'}.items():
    db.execute("INSERT INTO meta VALUES (?,?)", (k, v))
db.commit()
print(db.execute("select count(*) from units").fetchone(), db.execute("select count(*) from notes").fetchone())
