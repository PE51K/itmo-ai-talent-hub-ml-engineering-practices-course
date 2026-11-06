# Presenter notes: Apache Iceberg, table versions and time travel

The talk has a title slide and 10 numbered slides and runs about 14 minutes, which leaves 1 minute of the 15 for questions. Each time is an estimate: the length of the note at 130 spoken words per minute, rounded up to half a minute. Slide numbers are the ones printed on the slides. The sources of every claim are on the slides and in [`README.md`](README.md); [`lab/`](lab/README.md) runs each claim of slides 3-9 in Spark.

## Title slide (0.5 min)

The topic is how Apache Iceberg keeps versions of a table and how a reader goes back to an earlier version, which is called time travel. For a machine learning (ML) engineer, a version of a table is the exact training set a model was trained on. The talk explains what Iceberg does and how; it shows no code.

## Slide 1: a folder of Parquet files keeps only the latest state (1.5 min)

Start from a table stored as a folder of Parquet files: the table is whatever files the folder holds right now. It has three problems. A reader that lists the folder while a job writes into it gets part of the new files. An overwrite deletes old files, so yesterday's state of the table is gone. And nothing records which files made up the table at a given moment.

For ML, all three end in one failure: once the table has changed, nobody can read back the rows a model was trained on, so the training run cannot be reproduced and two models cannot be compared on the same data.

Iceberg's specification states the opposite as its goals: a write is never partially visible, every read uses a committed snapshot, and readers take no locks.

## Slide 2: Iceberg is an open table format (1.5 min)

Iceberg is a table format: a specification of metadata files plus libraries that read and write them, with no server of its own. The data stays in ordinary Parquet, Avro, or ORC files on S3, the Hadoop file system, or a local disk; Iceberg adds files that list which data files form the table.

Because the format is open, several engines work on the same table: Spark, Trino, Flink, Presto, Hive, and Impala. From Python, PyIceberg reads and writes tables without Java.

Ryan Blue and Dan Weeks started Iceberg at Netflix in 2017, it went to the Apache Software Foundation in November 2018, and it has been a top-level Apache project since May 2020. The current releases are Iceberg 1.12.0 from 30 September 2026 and PyIceberg 0.12.0 from 1 September 2026. Versions 1 to 3 of the table format are adopted; version 4 is in development. Slide 9 returns to the format versions; until then, "version" means a version of the table's data.

## Slide 3: each commit writes a new metadata file (1.5 min)

Walk the tree from top to bottom. The catalog maps a table name to its current metadata file. The metadata file holds the schemas, partition specs, snapshots, and named references. Each snapshot points to a manifest list, which points to manifests, which list data files with their column statistics.

A commit never edits a file. It writes new data files and new metadata, then asks the catalog to swap the pointer from the old metadata file to the new one. The swap is atomic, so a reader sees the whole commit or none of it.

A reader keeps using the snapshot it loaded until it refreshes, so commits during a long read do not disturb it. A writer assumes nobody commits first; if someone does, the swap fails and the writer retries on the new version. This is optimistic concurrency.

Files are written once and never changed, so Iceberg works on object stores such as S3. Planning a read follows the tree from one metadata file, with no listing of folders.

## Slide 4: a snapshot is one table version (1.5 min)

A snapshot is the complete list of data files in the table after one commit, so each snapshot is a version of the table. It records its ID, the ID of its parent, a sequence number that orders commits, the creation time, the ID of the schema, and the operation: append, replace, overwrite, or delete.

On the diagram, S1 appends data listed in manifest M1. S2 appends again: it writes a new manifest M2 and reuses M1 as it is, so an append costs only the new files. S3 is an overwrite: it writes M3 in place of M1. M1 is gone from S3, but S1 and S2 still list it, and its data files stay on storage. Time travel depends on this: an old snapshot is readable as long as the files it lists are not deleted.

When Spark syntax says "version", it means a snapshot ID.

## Slide 5: time travel by ID, timestamp, or name (1.5 min)

There are three ways to address a version. A snapshot ID gives exactly that snapshot. A timestamp gives the snapshot that was current at that moment. A name gives the snapshot that a tag or a branch points to. In Spark SQL these are the clauses `VERSION AS OF` with an ID or a name, and `TIMESTAMP AS OF` with a time; PyIceberg has a method for each of the three.

For timestamps, Iceberg uses the snapshot log, a list in the metadata file of which snapshot became current when. The log can differ from the parent chain: after a rollback, the table's current snapshot jumps back, and the log records that jump. Time travel by timestamp follows the log, so it returns the snapshot that readers got at that time.

Time travel to a timestamp earlier than the first logged snapshot raises an error. The metadata tables, such as the list of files or partitions, can also be read as of an earlier snapshot.

## Slide 6: an old snapshot reads with its own schema (1 min)

Every column has an integer ID that is unique in the table, and data files refer to columns by these IDs. So adding, dropping, renaming, or reordering a column changes only the metadata file; no data file is rewritten.

Each snapshot stores the ID of the schema that was current when it was created. In Spark, time travel by snapshot ID, timestamp, or tag returns the columns of that old schema: a feature column added last week does not appear in last month's training set. A read of a branch is the exception and uses the current schema.

Partitioning evolves the same way. Queries filter on column values, Iceberg derives the partition filters itself, which is called hidden partitioning, and files written under an old partition spec stay readable.

## Slide 7: tags and branches (1.5 min)

A snapshot ID is a 64-bit integer; Iceberg also lets you give a snapshot a name. A tag is a name for one snapshot, such as `train-v1`. A branch is a named line of snapshots that accepts new commits; `main` is the default branch.

Branches give a pattern called write-audit-publish. A job writes a new batch to an audit branch; readers of `main` do not see it. A check reads the branch, for example a data quality test. Only if it passes does `main` move forward to the audited snapshot, the arrow on the diagram.

Each tag and branch carries its own retention: how long the name is kept, and for a branch how many of its snapshots to keep and for how long. The Iceberg documentation gives examples: weekly tags kept for a month, a yearly tag kept forever, a test branch kept for 7 days.

## Slide 8: expiration removes unnamed snapshots older than 5 days (1.5 min)

Versions cost storage: a data file deleted from the table stays on storage while any snapshot still lists it. Snapshot expiration frees that storage. It is a maintenance procedure, `expire_snapshots` in Spark, that someone schedules.

The procedure keeps every snapshot that a tag or a branch points to. On each branch it also keeps the snapshots younger than the maximum age and at least the minimum number of recent ones. Everything else is removed, and then the data files that no remaining snapshot lists can be deleted.

The defaults are a maximum age of 5 days and a minimum of 1 snapshot; tags and branches are kept forever, and `main` never expires. The consequence for ML: a snapshot ID written into a run log a month ago can already be gone, while a tagged snapshot is still there. Time travel reaches only what retention keeps.

## Slide 9: format version 3 adds row lineage (1 min)

Here "version" means the version of the format, not of the data. Version 1 defined analytic tables over immutable files. Version 2 added row-level deletes without rewriting data files. Version 3 added row lineage, deletion vectors, new types, column default values, and encryption keys. Version 4 is in development.

Row lineage is the part about table versions. Each row gets a `_row_id` when it is added, and an engine keeps that ID when it updates the row. A second field records the sequence number of the commit that last changed the row, so the rows changed after a snapshot are those with a larger number. Updates written as equality deletes get new row IDs.

## Slide 10: a tag on the training table makes a run reproducible (1 min)

Before training, tag the current snapshot of the training table and log the tag and the snapshot ID with the run. A later read of that tag returns the same files and the same columns, however the table changed since, and expiration keeps it while the tag exists. Tag the evaluation table too, so that every model is scored on the same rows. Write new batches to an audit branch and publish to `main` only after the data checks pass, so training jobs read only checked data. With format version 3, row IDs connect predictions and labels to the rows they came from across versions.

## Questions to expect

| Question | Answer |
|---|---|
| Does time travel copy data? | No. An old snapshot lists files that are still on storage; a read of it opens those files. |
| What does a version cost? | The new metadata files of each commit, and the old data files that a kept snapshot still lists. Expiration frees both. |
| What is a catalog in practice? | A service or database that maps table names to metadata files and performs the atomic swap; PyIceberg supports REST, SQL, Hive, Glue, and DynamoDB catalogs. |
| Can two writers commit at the same time? | Yes. One swap wins; the other writer finds that its base is no longer current and retries on the new version. |
| Does Iceberg version models? | No. It versions tables; the run log links a model to the tag of the table it was trained on. |
