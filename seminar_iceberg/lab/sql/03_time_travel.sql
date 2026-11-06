CREATE NAMESPACE IF NOT EXISTS db;
DROP TABLE IF EXISTS db.reviews PURGE;
CREATE TABLE db.reviews (id BIGINT, text STRING, label INT) USING iceberg;
INSERT INTO db.reviews VALUES (1, 'battery lasts two days', 1), (2, 'screen cracked in a week', 0);
ALTER TABLE db.reviews CREATE TAG `train-v1`;
INSERT INTO db.reviews VALUES (3, 'fast delivery, works fine', 1);
INSERT INTO db.reviews VALUES (4, 'stopped charging after a month', 0);

-- What a training run logs: the snapshot ID and the commit time of its data.
DECLARE OR REPLACE VARIABLE train_id BIGINT;
SET VAR train_id = (SELECT snapshot_id FROM db.reviews.snapshots ORDER BY committed_at LIMIT 1);
DECLARE OR REPLACE VARIABLE train_ts TIMESTAMP;
SET VAR train_ts = (SELECT committed_at FROM db.reviews.snapshots ORDER BY committed_at LIMIT 1);

-- VERSION AS OF takes only a literal, so the logged ID goes in through EXECUTE IMMEDIATE.
EXECUTE IMMEDIATE 'SELECT * FROM db.reviews VERSION AS OF ' || train_id;
EXECUTE IMMEDIATE 'SELECT * FROM db.reviews TIMESTAMP AS OF :ts' USING train_ts AS ts;
SELECT * FROM db.reviews VERSION AS OF 'train-v1';
SELECT file_path, record_count FROM db.reviews.files VERSION AS OF 'train-v1';

DECLARE OR REPLACE VARIABLE by_id BIGINT;
EXECUTE IMMEDIATE 'SELECT count(*) FROM db.reviews VERSION AS OF ' || train_id INTO by_id;
DECLARE OR REPLACE VARIABLE by_ts BIGINT;
EXECUTE IMMEDIATE 'SELECT count(*) FROM db.reviews TIMESTAMP AS OF :ts' INTO by_ts USING train_ts AS ts;

-- A rollback moves main back to the tag; the snapshot log records the move, the parent chain does not change.
ALTER TABLE db.reviews CREATE TAG `before-rollback`;
CALL lab.system.set_current_snapshot(table => 'db.reviews', ref => 'train-v1');
SELECT made_current_at, snapshot_id, parent_id, is_current_ancestor FROM db.reviews.history ORDER BY made_current_at;
DECLARE OR REPLACE VARIABLE rolled_back_rows BIGINT;
SET VAR rolled_back_rows = (SELECT count(*) FROM db.reviews TIMESTAMP AS OF current_timestamp());
DECLARE OR REPLACE VARIABLE not_ancestors BIGINT;
SET VAR not_ancestors = (SELECT count(*) FROM db.reviews.history WHERE NOT is_current_ancestor);
CALL lab.system.set_current_snapshot(table => 'db.reviews', ref => 'before-rollback');

SELECT claim, CASE WHEN holds THEN 'ok' ELSE raise_error('failed: ' || claim) END AS result FROM (
  SELECT 'by snapshot ID: the 2 rows of the first insert' AS claim, by_id = 2 AS holds
  UNION ALL SELECT 'by the commit time of the first insert: the same 2 rows', by_ts = 2
  UNION ALL SELECT 'by tag: the same 2 rows',
    (SELECT count(*) FROM db.reviews VERSION AS OF 'train-v1') = 2
  UNION ALL SELECT 'the metadata table of files reads at the tag too: 1 file there, 3 now',
    (SELECT count(*) FROM db.reviews.files VERSION AS OF 'train-v1') = 1
    AND (SELECT count(*) FROM db.reviews.files) = 3
  UNION ALL SELECT 'during the rollback, time travel to the current time read the 2 rows of the tag', rolled_back_rows = 2
  UNION ALL SELECT 'during the rollback, 2 logged snapshots were not ancestors of the current one', not_ancestors = 2
  UNION ALL SELECT 'the snapshot log has 5 entries: 3 inserts, the rollback, the restore',
    (SELECT count(*) FROM db.reviews.history) = 5
  UNION ALL SELECT 'after the restore, main has the 4 rows again', (SELECT count(*) FROM db.reviews) = 4
);
