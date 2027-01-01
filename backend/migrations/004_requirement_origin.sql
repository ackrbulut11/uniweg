-- Who stated the value. The extraction is measured on its own answers only, so a
-- correction typed by a person must not count as one of them.
ALTER TABLE requirements ADD COLUMN origin text CHECK (origin IN ('llm', 'manual', 'example'));
UPDATE requirements SET origin = 'example';  -- only the invented programs existed so far
ALTER TABLE requirements ALTER COLUMN origin SET NOT NULL;
