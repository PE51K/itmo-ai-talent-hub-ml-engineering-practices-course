CREATE NAMESPACE IF NOT EXISTS db;
DROP TABLE IF EXISTS db.reviews PURGE;
CREATE TABLE db.reviews (id BIGINT, text STRING, label INT) USING iceberg;
INSERT INTO db.reviews VALUES (1, 'battery lasts two days', 1), (2, 'screen cracked in a week', 0);
INSERT INTO db.reviews VALUES (3, 'fast delivery, works fine', 1);
-- The default delete mode is copy-on-write: the file with row 1 is replaced by a file without it.
DELETE FROM db.reviews WHERE id = 1;

SELECT snapshot_id, parent_id, operation,
  summary['added-data-files'] AS added_files, summary['deleted-data-files'] AS removed_files,
  summary['total-records'] AS rows
FROM db.reviews.snapshots ORDER BY committed_at;
SELECT path, count(*) AS listed_by_snapshots FROM db.reviews.all_manifests GROUP BY path;
SELECT file_path FROM db.reviews.files;
SELECT DISTINCT file_path FROM db.reviews.all_data_files;

SELECT claim, CASE WHEN holds THEN 'ok' ELSE raise_error('failed: ' || claim) END AS result FROM (
  SELECT 'the operations are append, append, overwrite' AS claim,
    (SELECT array_join(collect_list(operation), ', ') FROM (SELECT operation FROM db.reviews.snapshots ORDER BY committed_at))
      = 'append, append, overwrite' AS holds
  UNION ALL SELECT 'the second insert reused the manifest of the first: one manifest is listed by 2 snapshots',
    (SELECT max(n) FROM (SELECT count(*) AS n FROM db.reviews.all_manifests GROUP BY path)) = 2
  UNION ALL SELECT 'the delete removed 1 data file from the new snapshot and added 1',
    (SELECT summary['deleted-data-files'] = '1' AND summary['added-data-files'] = '1'
     FROM db.reviews.snapshots WHERE operation = 'overwrite')
  UNION ALL SELECT 'older snapshots still list the removed file: 3 data files in all snapshots, 2 in the current one',
    (SELECT count(DISTINCT file_path) FROM db.reviews.all_data_files) = 3
    AND (SELECT count(*) FROM db.reviews.files) = 2
  UNION ALL SELECT 'the removed file is still on storage: 3 Parquet files in the data folder',
    (SELECT count(*) FROM binaryFile.`/warehouse/db/reviews/data`) = 3
);
