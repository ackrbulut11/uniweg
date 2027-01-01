-- Which file a text was extracted from, and which text of a source is in use. A
-- page can return to an older text, so "the newest row" is not always the current one.
ALTER TABLE source_versions ADD COLUMN snapshot_id bigint REFERENCES snapshots;
ALTER TABLE sources ADD COLUMN current_version_id bigint REFERENCES source_versions;

UPDATE sources s SET current_version_id = (
    SELECT source_version_id FROM source_versions v
    WHERE v.source_id = s.source_id
    ORDER BY fetched_at DESC, source_version_id DESC LIMIT 1);
