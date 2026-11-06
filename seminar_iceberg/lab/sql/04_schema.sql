CREATE NAMESPACE IF NOT EXISTS db;
DROP TABLE IF EXISTS db.reviews PURGE;
CREATE TABLE db.reviews (id BIGINT, text STRING, label INT, created_at TIMESTAMP) USING iceberg;
INSERT INTO db.reviews VALUES
  (1, 'battery lasts two days', 1, TIMESTAMP '2026-11-02 10:00:00'),
  (2, 'screen cracked in a week', 0, TIMESTAMP '2026-11-03 11:00:00');
ALTER TABLE db.reviews CREATE TAG `train-v1`;
ALTER TABLE db.reviews CREATE BRANCH `before-change`;

ALTER TABLE db.reviews ADD COLUMN lang STRING;
ALTER TABLE db.reviews RENAME COLUMN text TO review;
DECLARE OR REPLACE VARIABLE files_after_change BIGINT;
SET VAR files_after_change = (SELECT count(*) FROM binaryFile.`/warehouse/db/reviews/data`);
DECLARE OR REPLACE VARIABLE snapshots_after_change BIGINT;
SET VAR snapshots_after_change = (SELECT count(*) FROM db.reviews.snapshots);

-- Spark reads a tag with the schema of its snapshot and a branch with the current table schema.
SELECT * FROM db.reviews VERSION AS OF 'train-v1';
SELECT * FROM db.reviews VERSION AS OF 'before-change';

-- Hidden partitioning: new files are partitioned by the day of created_at, old files keep spec 0.
ALTER TABLE db.reviews ADD PARTITION FIELD days(created_at);
INSERT INTO db.reviews VALUES (3, 'la batería dura poco', 0, TIMESTAMP '2026-11-04 12:00:00', 'es');
SELECT spec_id, partition, file_path FROM db.reviews.files;
SELECT * FROM db.reviews WHERE created_at >= TIMESTAMP '2026-11-03 00:00:00';

SELECT claim, CASE WHEN holds THEN 'ok' ELSE raise_error('failed: ' || claim) END AS result FROM (
  SELECT 'adding and renaming a column wrote no data file and no snapshot' AS claim,
    files_after_change = 1 AND snapshots_after_change = 1 AS holds
  UNION ALL SELECT 'the tag reads the old column text',
    (SELECT count(text) FROM db.reviews VERSION AS OF 'train-v1') = 2
  UNION ALL SELECT 'the branch reads the new columns review and lang',
    (SELECT count(review) = 2 AND count(lang) = 0 FROM db.reviews VERSION AS OF 'before-change')
  UNION ALL SELECT 'the table has files of 2 partition specs',
    (SELECT count(DISTINCT spec_id) FROM db.reviews.files) = 2
  UNION ALL SELECT 'a filter on created_at returns rows from files of both specs',
    (SELECT count(*) FROM db.reviews WHERE created_at >= TIMESTAMP '2026-11-03 00:00:00') = 2
);
