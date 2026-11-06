# Presenter notes: Apache Iceberg, table versions and time travel

The talk has a title slide and 14 numbered slides in 6 parts and runs about 12.75 minutes, which leaves 2.25 minutes of the 15 for questions. Each time is an estimate: the length of the note at 130 spoken words per minute, rounded up to a quarter minute. Slide numbers are the ones printed on the slides; each slide shows its part at the bottom left. The sources of every claim are on the slides and in [`README.md`](README.md); [`lab/`](lab/README.md) runs the claims in Spark.

## Title slide (0.25 min)

Iceberg keeps versions of a table and lets a reader go back to them. The talk builds from basic terms to Iceberg's files, commits, and reads, and ends with machine learning (ML).

## Slide 1: a table is a schema and a set of data files (1 min)

The running example is a table of product reviews with a sentiment label. A table is rows with the same named, typed columns; the list of columns is the schema. The rows live in data files, here two Parquet files. Parquet is column-oriented: it stores the values of one column together. A partition is the rows that share a value, such as one day, so a query for one day skips the files of other days.

The files sit on object storage such as S3, a store of whole files. Iceberg needs only three operations from it: write a new file, read from any offset, and delete a file. It never edits a file in place and needs no rename, so it works on S3.

## Slide 2: a plain folder of data files has no commits (1 min)

A commit is a change that becomes visible all at once or not at all; that property is called atomic. A version is the state of the table's data after one commit, and time travel is a read of an earlier version.

A plain folder of Parquet files has none of them. A reader that lists the folder during a write gets part of the new files, an overwrite deletes yesterday's state, and nothing records which files formed the table at a given time.

For ML, the last row is the failure: once the table has changed, nobody can read back the rows a model was trained on, so the run cannot be repeated. Iceberg's specification sets the opposite as its goals.

## Slide 3: Iceberg is a table format (1 min)

Iceberg is a table format: a specification of metadata files plus the libraries that read and write them. It has no server of its own; the data stays in Parquet, Avro, or ORC files, and engines such as Spark, Trino, and PyIceberg work on the same tables. "Format version" means the version of the specification, with versions 1 to 3 in use; everywhere else, "version" means a version of the table's data.

The table maps each general term to Iceberg's. A version is a snapshot. A commit is a new metadata file plus an atomic swap of one pointer in the catalog. The list of data files is a manifest list that lists manifests. A name is a tag, which is fixed, or a branch, which moves with each commit.

## Slide 4: a tree of files under one catalog pointer (1 min)

Walk the tree from the top. The catalog maps the table name to the current metadata file. The metadata file, in JSON, holds the schemas, the snapshots, and their names. Each snapshot points to one manifest list, an Avro file with one row per manifest and its partition ranges. Each manifest has one row per data file, with the partition, the row count, and per column the minimum, maximum, and null count.

Two properties carry the rest of the talk. Every file is written once and never changed. And a reader reaches every file through the arrows, so it lists no folders: the specification sets as a goal that planning a scan takes a constant number of remote calls.

## Slide 5: the catalog keeps one pointer per table (1 min)

The catalog stores one thing per table: the location of the current metadata file. It is a service or a database, such as an Iceberg REST service, Hive Metastore, AWS Glue, or an SQL database, and it performs the atomic swap at each commit.

Everything else is files under the table location, by default in two folders. The metadata folder holds one metadata file per commit, here for the create and two inserts. Each insert also wrote one manifest list for its snapshot and one manifest. The data folder holds the Parquet files. Metadata records each file by its full path, so data files can also live elsewhere.

## Slide 6: the metadata file is one JSON document (0.75 min)

This is a shortened metadata file; real snapshot IDs are 64-bit integers, here they are 1 and 2. `current-snapshot-id` names what a plain read returns. `refs` holds the names: `main` is a branch and `train-v1` a tag, each with a snapshot ID. Each entry in `snapshots` has the ID, the parent, the sequence number, the commit time, the operation, the manifest list, and the ID of the schema it was written with. The two logs record which snapshot was current from when and the earlier metadata files. Each commit writes a full new copy of this file.

## Slide 7: a snapshot is one version, and snapshots share manifests (0.75 min)

A snapshot is the complete list of data files after one commit, so it is a version. S1 appends data listed in manifest M1. S2 appends again: it writes M2 and reuses M1, so an append writes only the new files. S3 is an overwrite and lists M3 in place of M1. S1 and S2 still list M1, so its data files stay on storage; time travel depends on this.

## Slide 8: a commit writes from the bottom up, then swaps one pointer (1 min)

A commit writes the tree from the bottom up: step 1 the data file, step 2 a manifest that lists it, step 3 a manifest list with the new manifest and M1, step 4 a metadata file with the new snapshot and `main` moved to it. Readers still see nothing, because the catalog points to the old metadata file.

Step 5 asks the catalog to swap the pointer from the base metadata file to the new one. The swap is atomic, so readers see the whole commit or none of it.

If two writers commit at once, the first swap wins and the catalog rejects the second. The second writer applies its change to the new version and retries; this is optimistic concurrency.

## Slide 9: deletes, updates, and schema changes also only add files (0.75 min)

In the default mode, copy-on-write, a delete or an update writes copies of the affected data files without the deleted rows; older snapshots still list the originals. In merge-on-read mode, the writer adds a delete file that marks rows as deleted, and readers apply it at read time; in format version 3, it is a deletion vector in a Puffin file. Schema and partitioning changes, tags, and branches write only a metadata file: columns are tracked by ID, so a rename rewrites no data.

## Slide 10: time travel is a normal read from an older snapshot (1 min)

Every read takes five steps. The engine gets the current metadata file and picks a snapshot, by default the current one. In its manifest list, it skips manifests whose partition ranges cannot match the filter; in the manifests, it skips data files whose column ranges cannot match. Then it reads the rest with the snapshot's schema.

Time travel changes only step 2: a snapshot ID is looked up in `snapshots`, a timestamp in the snapshot log, a name in `refs`. No data is copied. Spark reads an old snapshot with its own schema, so a column added last week does not appear in last month's training set; a branch is read with the current schema.

## Slide 11: tags and branches give snapshots names (0.75 min)

A snapshot ID is a 64-bit integer, so Iceberg lets you name snapshots. A tag names one snapshot and never moves. A branch is a named line of snapshots that accepts commits; `main` is the default one.

Branches give write-audit-publish. A job commits a batch to an `audit` branch, which readers of `main` do not see. A check reads the branch, for example a test that every label is 0 or 1. Only if it passes does `main` move to it. Each name also sets how long it is kept.

## Slide 12: expiration deletes old unnamed snapshots (1 min)

Old versions cost storage, and expiration frees it. `expire_snapshots` is a maintenance procedure that someone has to schedule. It keeps every snapshot that a tag or a branch points to and, on each branch, the snapshots younger than the maximum age and at least the minimum number of recent ones: by default 5 days and 1 snapshot. Then it deletes the data files that no kept snapshot lists.

On the timeline, S1 is older than 5 days but tagged, so it stays; S2 is older and unnamed, so it expires. For ML, a snapshot ID written into a run log a month ago can be gone, while a tagged snapshot is still there.

## Slide 13: three rules give a table versions (0.75 min)

Everything so far follows from three rules. Immutable files keep old versions readable, and deleted rows stay on storage until expiration. A tree per version that shares unchanged subtrees makes a version cost only its new metadata, and every commit writes a metadata file and a manifest list, even for one row. One atomic pointer per table makes a commit all or nothing, and writers to one table compete for it. Git keeps versions of code with the same rules, blobs, trees, commits with parents, and `git gc`, with one pointer per branch.

## Slide 14: a tag on the training table makes a run reproducible (0.75 min)

Before training, tag the current snapshot of the training table and log the tag and the snapshot ID with the run. A later read of the tag returns the same files and columns, however the table changed, and expiration keeps it while the tag exists. Tag the evaluation table too, so every model is scored on the same rows. Publish new batches to `main` only after the checks on the audit branch pass. In format version 3, `_row_id` stays with a row through updates, so predictions join back to their rows across versions.

## Questions to expect

| Question | Answer |
|---|---|
| Does time travel copy data? | No. An old snapshot lists files that are still on storage; a read of it opens those files. |
| What does a version cost? | The new metadata files of each commit, and the old data files that a kept snapshot still lists. Expiration frees both. |
| What does a rollback do? | It moves `main` back to an earlier snapshot. The snapshot log records the move and the parent chain does not change, so time travel by timestamp returns what readers got at that time. |
| Can two writers commit at the same time? | Yes. One swap wins; the other writer finds that its base is no longer current and retries on the new version. |
| Which catalogs does PyIceberg support? | REST, SQL, Hive, Glue, and DynamoDB. |
| Does Iceberg version models? | No. It versions tables; the run log links a model to the tag of the table it was trained on. |
