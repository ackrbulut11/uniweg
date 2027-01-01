-- A source that is no longer listed in data/sources.csv stays as history but is
-- left out of fetching and search.
ALTER TABLE sources
    ADD COLUMN active          boolean NOT NULL DEFAULT true,
    ADD COLUMN last_result     text CHECK (last_result IN
                                   ('new', 'unchanged', 'changed', 'manual', 'failed')),
    ADD COLUMN last_note       text,
    ADD COLUMN last_attempt_at timestamptz;

-- The file exactly as the server sent it. The bytes are in data/raw/<sha256>.<type>.
-- A row is added only when the content changes; rows are never deleted. The same
-- hash may come back later, so it is not unique.
CREATE TABLE snapshots (
    snapshot_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_id   bigint NOT NULL REFERENCES sources,
    sha256      text NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    media_type  text NOT NULL CHECK (media_type IN ('html', 'pdf')),
    origin      text NOT NULL CHECK (origin IN ('auto', 'manual')),
    fetched_at  timestamptz NOT NULL,   -- first time this content was seen
    seen_at     timestamptz NOT NULL    -- last time it was still the same
);
CREATE INDEX snapshots_by_source ON snapshots (source_id, snapshot_id DESC);
