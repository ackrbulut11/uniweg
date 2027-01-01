-- Chunks follow the headings now and can be found by words as well. They are derived
-- from source_versions, so the old ones are simply built again (app.rag.index).
TRUNCATE chunks;

ALTER TABLE chunks ADD COLUMN heading text NOT NULL;
ALTER TABLE chunks ADD COLUMN page integer;  -- NULL for web pages

-- The pages mix German and English, so every chunk is indexed by the word stems of both
-- languages. 'simple' keeps the words as they are written, for terms such as VPD.
-- Words of the heading count more (A) than words of the text (D).
ALTER TABLE chunks ADD COLUMN words tsvector NOT NULL GENERATED ALWAYS AS (
    setweight(to_tsvector('german', heading), 'A') ||
    setweight(to_tsvector('english', heading), 'A') ||
    to_tsvector('german', content) ||
    to_tsvector('english', content) ||
    to_tsvector('simple', heading || ' ' || content)
) STORED;

CREATE INDEX chunks_words ON chunks USING gin (words);
