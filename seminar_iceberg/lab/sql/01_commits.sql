CREATE NAMESPACE IF NOT EXISTS db;
DROP TABLE IF EXISTS db.reviews PURGE;
CREATE TABLE db.reviews (id BIGINT, text STRING, label INT) USING iceberg;
INSERT INTO db.reviews VALUES (1, 'battery lasts two days', 1), (2, 'screen cracked in a week', 0);
INSERT INTO db.reviews VALUES (3, 'fast delivery, works fine', 1);

SELECT timestamp, file, latest_snapshot_id FROM db.reviews.metadata_log_entries ORDER BY timestamp;
SELECT snapshot_id, parent_id, operation, manifest_list FROM db.reviews.snapshots ORDER BY committed_at;
SELECT path, added_snapshot_id, added_data_files_count FROM db.reviews.all_manifests;
SELECT file_path, file_format, record_count FROM db.reviews.files;

SELECT claim, CASE WHEN holds THEN 'ok' ELSE raise_error('failed: ' || claim) END AS result FROM (
  SELECT 'create and 2 inserts wrote 3 metadata files' AS claim,
    (SELECT count(*) FROM db.reviews.metadata_log_entries) = 3 AS holds
  UNION ALL SELECT 'each insert added 1 snapshot, the second with the first as its parent',
    (SELECT count(*) FROM db.reviews.snapshots) = 2
    AND (SELECT count(*) FROM db.reviews.snapshots WHERE parent_id IS NULL) = 1
  UNION ALL SELECT 'each snapshot has its own manifest list',
    (SELECT count(DISTINCT manifest_list) FROM db.reviews.snapshots) = 2
  UNION ALL SELECT 'the data files are Parquet',
    (SELECT bool_and(file_format = 'PARQUET') FROM db.reviews.files)
);
