-- A few values need two sentences, for example a level on one page and a score on another.
-- A list of {"quote": ..., "url": ...} next to the first quote.
ALTER TABLE requirements ADD COLUMN more_evidence jsonb NOT NULL DEFAULT '[]';
