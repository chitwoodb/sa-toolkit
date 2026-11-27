"""Parse NECA MLU 2015-16 pdftotext -layout output into labor-unit rows."""
import re, json, sys, csv

src = sys.argv[1]
lines = open(src, encoding='utf-8', errors='replace').read().split('\n')

UNITS = {'E', 'C', 'M', 'LF', 'FT', 'SF', 'CY', 'EA', 'HR', 'C/E'}
NUM = r'(\d+\.\d+|\d+)'
row_re = re.compile(
    r'^\s*(?:\d\s{2,})?(?P<desc>\S.*?)\s{2,}(?:(?P<rev>[Xx])\s{2,})?'
    r'(?P<n>\d+\.\d+)\s+(?P<d>\d+\.\d+)\s+(?P<vd>\d+\.\d+)\s+(?P<unit>[A-Z]{1,2})\b(?:\s+\d{1,2})?\s*$')
row2_re = re.compile(  # rows with only some columns filled
    r'^\s*(?:\d\s{2,})?(?P<desc>\S.*?)\s{2,}(?:(?P<rev>[Xx])\s{2,})?'
    r'(?P<n>\d+\.\d+)\s+(?P<unit>[A-Z]{1,2})\b(?:\s+\d{1,2})?\s*$')
sec_re = re.compile(r'Section\s+(\d+)\s*-\s*(.+?)\s*$')
page_re = re.compile(r'(?:^|\s)(\d{1,2}-\d{1,3})\s+©|©.*Association\s+(\d{1,2}-\d{1,3})\s*$')
hdr_skip = re.compile(r'NECA Manual of Labor Units|Edition|^\s*Description\s+Rev|Very\s+Company|Table of Contents|Difficult\s+Experience')

# find where the tables start (first "Section 1 -" running header after TOC pages); TOC lines end with page refs like 2-22
toc_re = re.compile(r'\s\d{1,2}-\d{1,3}\s*$|\s[A-Z]?-?\d+\s*$')

rows = []
section_no, section = None, None
heading = None
prev_head = False
notes = []
page_lines = []  # buffer per page to assign page number at footer
pending = []

def flush(page):
    for r in pending:
        r['page'] = page
        rows.append(r)
    pending.clear()

for ln in lines:
    m = sec_re.search(ln)
    if m and 'Table of Contents' not in ln and len(ln.strip()) < 90 and ln.strip().startswith('Section'):
        section_no, section = int(m.group(1)), m.group(2).strip()
        continue
    pm = page_re.search(ln)
    if pm:
        flush(pm.group(1) or pm.group(2))
        continue
    if not ln.strip():
        prev_head = False
        continue
    if hdr_skip.search(ln) or section is None:
        continue
    mm = row_re.match(ln)
    if mm:
        if mm.group('unit') in ('X',):
            continue
        prev_head = False
        pending.append(dict(section_no=section_no, section=section, heading=heading,
                            item=re.sub(r'\s{2,}', ' ', mm.group('desc')).strip(),
                            normal=float(mm.group('n')), difficult=float(mm.group('d')),
                            very_difficult=float(mm.group('vd')), unit=mm.group('unit'),
                            revised=bool(mm.group('rev'))))
        continue
    mm = row2_re.match(ln)
    if mm:
        pending.append(dict(section_no=section_no, section=section, heading=heading,
                            item=re.sub(r'\s{2,}', ' ', mm.group('desc')).strip(),
                            normal=float(mm.group('n')), difficult=None, very_difficult=None,
                            unit=mm.group('unit'), revised=bool(mm.group('rev'))))
        continue
    # heading candidate: text only, no trailing page ref (TOC), not too long
    t = ln.strip()
    t = re.sub(r'^\d\s{2,}', '', t)            # left tab digit
    t = re.sub(r'\s{2,}\d$', '', t)            # right tab digit
    t2 = re.sub(r'\s{2,}[Xx]$', '', t)
    if toc_re.search(t) and re.search(r'\d-\d', t):
        continue
    if re.search(r'\d+\.\d+', t2):
        continue
    if 3 <= len(t2) <= 110 and not t2.startswith(('•', '-', '−')):
        t2 = re.sub(r'\s{2,}', ' ', t2)
        heading = (heading + ' ' + t2) if prev_head and heading else t2
        prev_head = True
        continue
    prev_head = False

flush(None)
with open(sys.argv[2], 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['id','section_no','section','heading','item','normal','difficult','very_difficult','unit','revised','page'])
    w.writeheader()
    for i, r in enumerate(rows, 1):
        r['id'] = i
        w.writerow(r)
print(len(rows))
