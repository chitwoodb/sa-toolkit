#!/usr/bin/env python3
"""Source Automation labor-unit books: lookup, takeoff, book-vs-book comparison and scoreboard.

Every book lives in labor-units/books/<book>/data/units.sqlite and follows schema.sql.
Default book: neca-mlu-2015 (override with --book or env LU_BOOK).

Lookup (one book):
  labor_units.py books                                   list installed books
  labor_units.py [--book B] search <words...> [--section N] [--limit 40]
  labor_units.py [--book B] get <id> [<id> ...]
  labor_units.py [--book B] est <id> <qty> [--col normal|difficult|very_difficult]
  labor_units.py [--book B] notes [<section_no>]         scope / not-included / adjustments (0 = intro)
  labor_units.py [--book B] sections | meta

Takeoff and comparison (all books in the takeoff file):
  labor_units.py compare <takeoff.csv> [--factor 1.25] [--log JOB --desc "..."]
      takeoff.csv columns: line,description,qty,col,sa_hours,note,<book>,<book>...
        qty      physical quantity: feet for conduit/wire (wire = run x conductors + makeup), pieces otherwise
        col      normal | difficult | very_difficult (each book maps it to its own condition column)
        sa_hours SA allowance hours for items no book covers (same for every book)
        <book>   that book's unit id for the line (blank = book has no unit; flagged as a gap)
      --factor applies SA's condition/rework factor equally to every book.
      --log appends one row per book to comparisons/log.csv.
  labor_units.py quoted <JOB> <man_hours>                record the man-hours actually quoted
  labor_units.py actual <JOB> <man_hours> [--source "WFM JO######"]   record actual field man-hours
  labor_units.py score                                   which book is closer to actual, job by job and overall
"""
import argparse, csv, datetime, glob, os, sqlite3, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
BOOKS = os.path.join(ROOT, 'books')
LOG = os.path.join(ROOT, 'comparisons', 'log.csv')
LOG_FIELDS = ['job', 'date', 'description', 'book', 'raw_manhours', 'factor', 'adjusted_manhours',
              'gap_lines', 'quoted_manhours', 'actual_manhours', 'actual_source', 'note']
COLS = ['normal', 'difficult', 'very_difficult']

def books():
    return sorted(os.path.basename(os.path.dirname(os.path.dirname(p)))
                  for p in glob.glob(os.path.join(BOOKS, '*', 'data', 'units.sqlite')))

def con(book):
    p = os.path.join(BOOKS, book, 'data', 'units.sqlite')
    if not os.path.exists(p):
        sys.exit(f'book {book!r} not found; installed: {", ".join(books())}')
    c = sqlite3.connect(p); c.row_factory = sqlite3.Row; return c

def fmt(r):
    v = lambda x: '-' if x is None else f'{x:g}'
    return (f"{r['id']:>6}  {r['page']:<6} {r['unit']:<3} N {v(r['normal']):>6}  D {v(r['difficult']):>6}  "
            f"VD {v(r['very_difficult']):>6}  | {(r['heading'] or '')[:70]} | {r['item']}")

def hours(r, qty, col):
    val = r[col] if r[col] is not None else r['normal']
    return qty * val / (r['unit_divisor'] or 1), val

def read_log():
    if not os.path.exists(LOG): return []
    return list(csv.DictReader(open(LOG, newline='')))

def write_log(rows):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=LOG_FIELDS); w.writeheader()
        for r in rows: w.writerow({k: r.get(k, '') for k in LOG_FIELDS})

def set_field(job, field, value, extra=None):
    rows = read_log(); hit = 0
    for r in rows:
        if r['job'] == job:
            r[field] = value; hit += 1
            if extra: r.update(extra)
    if not hit: sys.exit(f'job {job} not in log; run compare --log {job} first')
    write_log(rows); print(f'{job}: {field} = {value} on {hit} book rows')

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--book', default=os.environ.get('LU_BOOK', 'neca-mlu-2015'))
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('books')
    s = sp.add_parser('search'); s.add_argument('words', nargs='+'); s.add_argument('--section', type=int); s.add_argument('--limit', type=int, default=40)
    g = sp.add_parser('get'); g.add_argument('ids', nargs='+', type=int)
    e = sp.add_parser('est'); e.add_argument('id', type=int); e.add_argument('qty', type=float); e.add_argument('--col', default='normal', choices=COLS)
    n = sp.add_parser('notes'); n.add_argument('section', nargs='?', type=int)
    sp.add_parser('sections'); sp.add_parser('meta')
    cp = sp.add_parser('compare'); cp.add_argument('file'); cp.add_argument('--factor', type=float, default=1.0)
    cp.add_argument('--log'); cp.add_argument('--desc', default='')
    q = sp.add_parser('quoted'); q.add_argument('job'); q.add_argument('hours', type=float)
    a = sp.add_parser('actual'); a.add_argument('job'); a.add_argument('hours', type=float); a.add_argument('--source', default='')
    sp.add_parser('score')
    a = ap.parse_args()

    if a.cmd == 'books':
        for b in books():
            m = dict((r['key'], r['value']) for r in con(b).execute('SELECT * FROM meta'))
            print(f"{b:<20} {m.get('rows','?'):>6} rows  {m.get('title','')}")
        return
    if a.cmd in ('search', 'get', 'est', 'notes', 'sections', 'meta'):
        c = con(a.book)
    if a.cmd == 'search':
        sql = 'SELECT * FROM units WHERE 1=1'; p = []
        for w in a.words:
            sql += ' AND (lower(heading) LIKE ? OR lower(item) LIKE ?)'; p += [f'%{w.lower()}%'] * 2
        if a.section is not None: sql += ' AND section_no=?'; p.append(a.section)
        rows = c.execute(sql + ' ORDER BY id LIMIT ?', p + [a.limit]).fetchall()
        for r in rows: print(fmt(r))
        print(f'-- {len(rows)} rows in {a.book}' + (' (limit hit, narrow the search)' if len(rows) == a.limit else ''))
    elif a.cmd == 'get':
        for i in a.ids:
            r = c.execute('SELECT * FROM units WHERE id=?', (i,)).fetchone(); print(fmt(r) if r else f'{i}: not found')
    elif a.cmd == 'est':
        r = c.execute('SELECT * FROM units WHERE id=?', (a.id,)).fetchone(); h, val = hours(r, a.qty, a.col)
        print(fmt(r)); print(f'{a.qty:g} x {val:g} / {r["unit_divisor"]:g} ({a.col}) = {h:.2f} man-hours')
    elif a.cmd == 'notes':
        rows = c.execute('SELECT * FROM notes' + (' WHERE section_no=?' if a.section is not None else ' ORDER BY section_no'),
                         (() if a.section is None else (a.section,))).fetchall()
        for r in rows:
            print(f"=== {r['section_no']}: {r['title']}"); print(r['body'] if a.section is not None else r['body'][:300] + ' ...\n')
    elif a.cmd == 'sections':
        for r in c.execute('SELECT section_no, section, count(*) n FROM units GROUP BY section_no ORDER BY section_no'):
            print(f"{r['section_no']:>3}  {r['n']:>5} rows  {r['section']}")
    elif a.cmd == 'meta':
        for r in c.execute('SELECT * FROM meta'): print(f"{r['key']}: {r['value']}")

    elif a.cmd == 'compare':
        lines = list(csv.DictReader(open(a.file, newline='')))
        bks = [b for b in books() if b in (lines[0].keys() if lines else [])]
        if not bks: sys.exit('takeoff has no book id columns (add a column named after each book, e.g. neca-mlu-2015)')
        cons = {b: con(b) for b in bks}
        tot = {b: 0.0 for b in bks}; gaps = {b: 0 for b in bks}; sa_tot = 0.0
        print(f"{'line':<5} {'description':<42} {'qty':>7} {'col':<10} " + ' '.join(f'{b[:14]:>14}' for b in bks) + f" {'SA allow':>9}")
        for ln in lines:
            qty = float(ln.get('qty') or 0); col = (ln.get('col') or 'normal').strip(); sa = float(ln.get('sa_hours') or 0); sa_tot += sa
            cells = []
            for b in bks:
                uid = (ln.get(b) or '').strip()
                if not uid:
                    cells.append(f"{'gap' if not sa else '-':>14}"); gaps[b] += 0 if sa else 1; continue
                r = cons[b].execute('SELECT * FROM units WHERE id=?', (int(uid),)).fetchone()
                h, _ = hours(r, qty, col); tot[b] += h; cells.append(f'{h:>14.2f}')
            print(f"{ln.get('line',''):<5} {ln.get('description','')[:42]:<42} {qty:>7g} {col:<10} " + ' '.join(cells) + f' {sa:>9.2f}')
        print('-' * 100)
        out = []
        for b in bks:
            raw = tot[b] + sa_tot; adj = raw * a.factor
            print(f'{b:<20} book {tot[b]:7.2f} + SA allowance {sa_tot:5.2f} = {raw:7.2f} raw  x {a.factor:g} = {adj:7.2f} man-hours'
                  f'  ({adj/2:.2f} crew hours)' + (f'  [{gaps[b]} gap lines]' if gaps[b] else ''))
            out.append(dict(job=a.log, date=datetime.date.today().isoformat(), description=a.desc, book=b,
                            raw_manhours=f'{raw:.2f}', factor=f'{a.factor:g}', adjusted_manhours=f'{adj:.2f}', gap_lines=gaps[b]))
        if a.log:
            rows = [r for r in read_log() if not (r['job'] == a.log and r['book'] in bks)]
            keep = {r['book']: r for r in read_log() if r['job'] == a.log}
            for o in out:  # keep quoted/actual already recorded
                for k in ('quoted_manhours', 'actual_manhours', 'actual_source', 'note'):
                    o[k] = keep.get(o['book'], {}).get(k, '')
            write_log(rows + out); print(f'logged {a.log} to {os.path.relpath(LOG, ROOT)}')
    elif a.cmd == 'quoted':
        set_field(a.job, 'quoted_manhours', f'{a.hours:g}')
    elif a.cmd == 'actual':
        set_field(a.job, 'actual_manhours', f'{a.hours:g}', {'actual_source': a.source})
    elif a.cmd == 'score':
        rows = read_log(); jobs = {}
        for r in rows: jobs.setdefault(r['job'], []).append(r)
        wins = {}; err = {}; n = {}
        print(f"{'job':<12} {'book':<20} {'estimate':>9} {'quoted':>8} {'actual':>8} {'error':>8}")
        for j, rs in jobs.items():
            best = None
            for r in rs:
                act = float(r['actual_manhours']) if r['actual_manhours'] else None
                est = float(r['adjusted_manhours'])
                e = (est - act) / act * 100 if act else None
                print(f"{j:<12} {r['book']:<20} {est:>9.2f} {r['quoted_manhours'] or '-':>8} {r['actual_manhours'] or '-':>8} "
                      + (f'{e:>+7.1f}%' if e is not None else f"{'open':>8}"))
                if e is not None:
                    err[r['book']] = err.get(r['book'], 0) + abs(e); n[r['book']] = n.get(r['book'], 0) + 1
                    if best is None or abs(e) < best[1]: best = (r['book'], abs(e))
            if best and len(rs) > 1: wins[best[0]] = wins.get(best[0], 0) + 1
        print('\nOverall (jobs with actuals): ' + (', '.join(
            f"{b}: avg miss {err[b]/n[b]:.1f}% over {n[b]} jobs, closest on {wins.get(b,0)}" for b in sorted(err)) or 'no actuals yet'))

if __name__ == '__main__':
    main()
