CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE programs (
    program_id   text PRIMARY KEY,
    university   text NOT NULL,
    program      text NOT NULL,
    degree_level text NOT NULL CHECK (degree_level IN ('bachelor', 'master', 'doctorate')),
    departments  text[] NOT NULL CHECK (cardinality(departments) > 0),
    is_example   boolean NOT NULL DEFAULT false
);

-- One official page or PDF. program_id is NULL for university-wide sources.
CREATE TABLE sources (
    source_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    program_id   text REFERENCES programs,
    university   text NOT NULL,
    degree_level text NOT NULL CHECK (degree_level IN ('bachelor', 'master', 'doctorate', 'all')),
    departments  text[] NOT NULL CHECK (cardinality(departments) > 0),
    url          text NOT NULL,
    type         text NOT NULL,
    is_example   boolean NOT NULL DEFAULT false,
    UNIQUE NULLS NOT DISTINCT (program_id, url)
);

-- The text of a source at one point in time. Old versions are never deleted.
CREATE TABLE source_versions (
    source_version_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_id         bigint NOT NULL REFERENCES sources,
    sha256            text NOT NULL,
    content           text NOT NULL,
    fetched_at        timestamptz NOT NULL DEFAULT now(),
    UNIQUE (source_id, sha256)
);

CREATE TABLE requirements (
    requirement_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    program_id        text NOT NULL REFERENCES programs,
    field             text NOT NULL,
    value             jsonb,              -- NULL: the source does not state one
    quote             text,
    source_version_id bigint REFERENCES source_versions,
    checked_at        date NOT NULL,
    ambiguous         boolean NOT NULL DEFAULT false,
    note              text,
    alternative_group text,
    review_status     text NOT NULL DEFAULT 'pending'
                      CHECK (review_status IN ('pending', 'approved', 'rejected')),
    reviewed_at       timestamptz,
    superseded_at     timestamptz,        -- set when a newer extraction replaces the row
    CHECK (value IS NULL OR (quote IS NOT NULL AND source_version_id IS NOT NULL))
);

-- At most one current value per program and field.
CREATE UNIQUE INDEX requirements_current
    ON requirements (program_id, field) WHERE superseded_at IS NULL;

-- 384 is the output size of multilingual-e5-small.
CREATE TABLE chunks (
    chunk_id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_version_id bigint NOT NULL REFERENCES source_versions,
    ordinal           integer NOT NULL,
    content           text NOT NULL,
    embedding         vector(384) NOT NULL,
    UNIQUE (source_version_id, ordinal)
);
