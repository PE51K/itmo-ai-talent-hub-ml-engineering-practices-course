CREATE NAMESPACE IF NOT EXISTS db;
DROP TABLE IF EXISTS db.reviews PURGE;
-- Merge-on-read makes UPDATE and DELETE write deletion vectors instead of rewriting data files.
CREATE TABLE db.reviews (id BIGINT, text STRING, label INT) USING iceberg
  TBLPROPERTIES ('format-version' = '3', 'write.update.mode' = 'merge-on-read', 'write.delete.mode' = 'merge-on-read');
INSERT INTO db.reviews VALUES
  (1, 'battery lasts two days', 1), (2, 'screen cracked in a week', 1), (3, 'fast delivery, works fine', 1);
INSERT INTO db.reviews VALUES (4, 'stopped charging after a month', 0);
SELECT id, label, _row_id, _last_updated_sequence_number FROM db.reviews ORDER BY id;

DECLARE OR REPLACE VARIABLE row_id_before BIGINT;
SET VAR row_id_before = (SELECT _row_id FROM db.reviews WHERE id = 2);
UPDATE db.reviews SET label = 0 WHERE id = 2;
DELETE FROM db.reviews WHERE id = 3;
SELECT id, label, _row_id, _last_updated_sequence_number FROM db.reviews ORDER BY id;
SELECT content, file_format, record_count, referenced_data_file FROM db.reviews.delete_files;

SELECT claim, CASE WHEN holds THEN 'ok' ELSE raise_error('failed: ' || claim) END AS result FROM (
  SELECT 'the update kept the _row_id of row 2' AS claim,
    (SELECT _row_id FROM db.reviews WHERE id = 2) = row_id_before AS holds
  UNION ALL SELECT 'the update set _last_updated_sequence_number of row 2 to 3, the third commit',
    (SELECT _last_updated_sequence_number FROM db.reviews WHERE id = 2) = 3
  UNION ALL SELECT 'only row 2 changed after the commit with sequence number 2',
    (SELECT array_join(collect_list(CAST(id AS STRING)), ',') FROM db.reviews WHERE _last_updated_sequence_number > 2) = '2'
  UNION ALL SELECT 'the delete wrote a deletion vector in a Puffin file',
    (SELECT bool_or(content = 1 AND file_format = 'PUFFIN') FROM db.reviews.delete_files)
);
