# Lab: the features of the pitch in Spark and Iceberg

Docker Compose runs two containers: Spark 4.1.4 with the Iceberg 1.12.0 runtime, and the Apache Iceberg REST catalog fixture 1.10.1, which keeps its catalog in SQLite. Both share the folder `warehouse/`, so the metadata and data files of every table are on the host; `warehouse/db/reviews/metadata/*.metadata.json` opens in any editor. Each file in `sql/` creates its own table `db.reviews`, prints the metadata tables it reads, and ends with a table of claims from the slides: each claim prints `ok`, or the run stops with `failed: <claim>` and a non-zero exit code.

## Run

```sh
docker compose up -d --build
docker compose exec spark spark-sql -f /sql/01_commits.sql
for f in sql/0*.sql; do docker compose exec spark spark-sql -f /$f || break; done
docker compose exec spark spark-sql    # interactive shell; the default catalog is lab
docker compose down                    # stop; delete warehouse/ to start from an empty catalog
```

On a Mac with Apple silicon and colima (4 CPUs, 8 GB), each file took 6-11 s, and all 7 took 52 s on an empty warehouse. The Spark image is 1.77 GB and the catalog image 824 MB.

## Files

Slide numbers are the ones printed on the slides.

| File | Slide | Claims checked |
|---|---|---|
| `sql/01_commits.sql` | 8 | One metadata file per commit; one snapshot per insert, with its parent; one manifest list per snapshot; Parquet data files |
| `sql/02_snapshots.sql` | 7, 9 | Operations append, append, overwrite; one manifest shared by 2 snapshots; the file a delete replaced is still listed by older snapshots and still on storage |
| `sql/03_time_travel.sql` | 10 | The same rows by snapshot ID, by commit time, and by tag; a metadata table read at a tag; a rollback recorded in the snapshot log but not in the parent chain |
| `sql/04_schema.sql` | 9, 10 | A column change writes no data file and no snapshot; a tag reads the old columns, a branch the current ones; one filter reads files of 2 partition specs |
| `sql/05_branches.sql` | 11 | Retention of a tag and a branch; write-audit-publish with a label check before the fast-forward of `main` |
| `sql/06_expiration.sql` | 12 | Nothing expires under the 5-day default; a tag keeps its snapshot and the files it lists; without the tag, both are deleted |
| `sql/07_row_lineage.sql` | 9, 14 | In format version 3, an update keeps `_row_id` and sets `_last_updated_sequence_number`; a delete writes a deletion vector in a Puffin file |

Slide 14 combines the tag of `03_time_travel.sql`, the audit branch of `05_branches.sql`, and the retention of `06_expiration.sql`. The rollback in `03_time_travel.sql` is in the questions of [`notes.md`](../notes.md).

## Checks outside the SQL files

The catalog holds one pointer per table. After any SQL file, print it, add a row, and print it again; the metadata file number goes up by 1:

```sh
curl -s localhost:8181/v1/namespaces/db/tables/reviews | grep -o '"metadata-location":"[^"]*"'
docker compose exec spark spark-sql -e "INSERT INTO db.reviews (id, text, label) VALUES (99, 'one more row', 1)"
curl -s localhost:8181/v1/namespaces/db/tables/reviews | grep -o '"metadata-location":"[^"]*"'
```

A commit states which snapshot of `main` it was built on, and the catalog rejects it with HTTP 409 when `main` has moved since. This request claims snapshot 1, which is not the current snapshot; a writer with a stale base gets the same answer and retries on the new version:

```sh
curl -s -X POST localhost:8181/v1/namespaces/db/tables/reviews -H 'Content-Type: application/json' \
  -d '{"requirements": [{"type": "assert-ref-snapshot-id", "ref": "main", "snapshot-id": 1}], "updates": []}' \
  | grep -o '"message":"[^"]*"'
```

Time travel to a time before the first snapshot fails with `Cannot find a snapshot older than 2000-01-01T00:00:00+00:00`:

```sh
docker compose exec spark spark-sql -e "SELECT * FROM db.reviews TIMESTAMP AS OF '2000-01-01 00:00:00'" 2>&1 | grep -m1 "Cannot find"
```
