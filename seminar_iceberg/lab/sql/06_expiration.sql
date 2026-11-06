CREATE NAMESPACE IF NOT EXISTS db;
DROP TABLE IF EXISTS db.reviews PURGE;
CREATE TABLE db.reviews (id BIGINT, text STRING, label INT) USING iceberg;
INSERT INTO db.reviews VALUES (1, 'battery lasts two days', 1), (2, 'screen cracked in a week', 0);
ALTER TABLE db.reviews CREATE TAG `train-v1`;
INSERT INTO db.reviews VALUES (3, 'fast delivery, works fine', 1);
DELETE FROM db.reviews WHERE id = 1;

-- With no arguments, expiration uses the defaults: snapshots older than 5 days, keeping at least 1.
CALL lab.system.expire_snapshots(table => 'db.reviews');
DECLARE OR REPLACE VARIABLE after_default BIGINT;
SET VAR after_default = (SELECT count(*) FROM db.reviews.snapshots);

CALL lab.system.expire_snapshots(table => 'db.reviews', older_than => current_timestamp());
SELECT snapshot_id, operation FROM db.reviews.snapshots ORDER BY committed_at;
DECLARE OR REPLACE VARIABLE after_now BIGINT;
SET VAR after_now = (SELECT count(*) FROM db.reviews.snapshots);
DECLARE OR REPLACE VARIABLE files_with_tag BIGINT;
SET VAR files_with_tag = (SELECT count(*) FROM binaryFile.`/warehouse/db/reviews/data`);
DECLARE OR REPLACE VARIABLE tag_rows BIGINT;
SET VAR tag_rows = (SELECT count(*) FROM db.reviews VERSION AS OF 'train-v1');

ALTER TABLE db.reviews DROP TAG `train-v1`;
CALL lab.system.expire_snapshots(table => 'db.reviews', older_than => current_timestamp());

SELECT claim, CASE WHEN holds THEN 'ok' ELSE raise_error('failed: ' || claim) END AS result FROM (
  SELECT 'with the defaults, all 3 snapshots stayed: none is older than 5 days' AS claim, after_default = 3 AS holds
  UNION ALL SELECT 'expiring everything older than now kept 2: the tagged snapshot and the current one', after_now = 2
  UNION ALL SELECT 'the tag still read its 2 rows', tag_rows = 2
  UNION ALL SELECT 'the file that the delete replaced stayed on storage while the tag listed it', files_with_tag = 3
  UNION ALL SELECT 'without the tag, the next expiration kept 1 snapshot and deleted that file',
    (SELECT count(*) FROM db.reviews.snapshots) = 1
    AND (SELECT count(*) FROM binaryFile.`/warehouse/db/reviews/data`) = 2
);
