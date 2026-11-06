CREATE NAMESPACE IF NOT EXISTS db;
DROP TABLE IF EXISTS db.reviews PURGE;
CREATE TABLE db.reviews (id BIGINT, text STRING, label INT) USING iceberg;
INSERT INTO db.reviews VALUES (1, 'battery lasts two days', 1), (2, 'screen cracked in a week', 0);
ALTER TABLE db.reviews CREATE TAG `train-v1` RETAIN 180 DAYS;
ALTER TABLE db.reviews CREATE BRANCH audit RETAIN 7 DAYS WITH SNAPSHOT RETENTION 2 SNAPSHOTS;
SELECT name, type, snapshot_id, max_reference_age_in_ms, min_snapshots_to_keep FROM db.reviews.refs;

-- Write-audit-publish: with spark.wap.branch set, this session writes to the audit branch.
ALTER TABLE db.reviews SET TBLPROPERTIES ('write.wap.enabled' = 'true');
SET spark.wap.branch = audit;
INSERT INTO db.reviews VALUES (3, 'fast delivery, works fine', 1), (4, 'stopped charging after a month', 0);
RESET spark.wap.branch;

DECLARE OR REPLACE VARIABLE main_before BIGINT;
SET VAR main_before = (SELECT count(*) FROM db.reviews);
SELECT * FROM db.reviews VERSION AS OF 'audit';

-- The audit: a label outside 0 and 1 stops the file here, before main moves.
SELECT claim, CASE WHEN holds THEN 'ok' ELSE raise_error('failed: ' || claim) END AS result FROM (
  SELECT 'every label on the audit branch is 0 or 1' AS claim, bool_and(label IN (0, 1)) AS holds
  FROM db.reviews VERSION AS OF 'audit'
);
CALL lab.system.fast_forward('db.reviews', 'main', 'audit');

SELECT claim, CASE WHEN holds THEN 'ok' ELSE raise_error('failed: ' || claim) END AS result FROM (
  SELECT 'before the publish, readers of main saw 2 rows' AS claim, main_before = 2 AS holds
  UNION ALL SELECT 'after the publish, main has the 4 rows of the audit branch',
    (SELECT count(*) FROM db.reviews) = 4
    AND (SELECT count(DISTINCT snapshot_id) FROM db.reviews.refs WHERE name IN ('main', 'audit')) = 1
  UNION ALL SELECT 'the tag still reads 2 rows', (SELECT count(*) FROM db.reviews VERSION AS OF 'train-v1') = 2
  UNION ALL SELECT 'the tag is kept 180 days, the branch 7 days with at least 2 snapshots',
    (SELECT max_reference_age_in_ms FROM db.reviews.refs WHERE name = 'train-v1') = 180 * 86400000L
    AND (SELECT max_reference_age_in_ms = 7 * 86400000L AND min_snapshots_to_keep = 2
         FROM db.reviews.refs WHERE name = 'audit')
);
