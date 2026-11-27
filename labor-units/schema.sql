-- Common schema every labor-unit book must follow (books/<book>/data/units.sqlite).
-- The tools read only these columns, so any book built to this schema works in search, takeoff, compare and score.
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
  -- required keys: book (folder name), title, source, columns (what normal/difficult/very_difficult mean in this book),
  --                unit_codes, built (date), rows, use
CREATE TABLE units(
  id INTEGER PRIMARY KEY,      -- stable within a book version; takeoffs store it
  section_no INT, section TEXT,
  heading TEXT,                -- table title (plus any notes printed with it)
  item TEXT,                   -- row: size, rating, description
  normal REAL,                 -- man-hours, easiest condition the book prints
  difficult REAL,              -- second condition column (NULL if the book has one column)
  very_difficult REAL,         -- third condition column (NULL if none)
  unit TEXT,                   -- book's own unit code (E, C, M, LF, EA, ...)
  unit_divisor REAL,           -- quantity divisor: 1 each, 100 per-hundred, 1000 per-thousand
  revised INT,                 -- 1 if the book flags the row as revised
  page TEXT);                  -- printed page reference, for checking against the book
CREATE TABLE notes(id INTEGER PRIMARY KEY, section_no INT, title TEXT, body TEXT);
  -- section_no 0 = introduction / general adjustments; one row per section's scope, exclusions, application rules
