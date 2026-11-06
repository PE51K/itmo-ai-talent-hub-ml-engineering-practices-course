# Seminar pitch: Apache Iceberg, table versions and time travel

The pitch explains how Apache Iceberg keeps every committed state of a table as a snapshot and how a reader returns to an earlier snapshot by its ID, a timestamp, or a tag or branch name. The assigned topic is "Apache Iceberg: версии таблиц и time travel"; Gregory Matsnev presents it on 23.11.2026, with a limit of 15 minutes. The pitch has no code and no live demonstration; the lab is for preparation.

| File | Content |
|---|---|
| [`slides/slides.tex`](slides/slides.tex) | A title slide and 14 slides in 6 parts, from basic terms to the general pattern; beamer with the metropolis theme |
| [`slides/slides.pdf`](slides/slides.pdf) | The compiled slides |
| [`notes.md`](notes.md) | What to say on each slide, with time estimates and answers to expected questions |
| [`lab/`](lab/README.md) | Docker Compose setup with Spark and an Iceberg REST catalog; SQL files that check the claims of the slides, mapped to slide numbers in its README |

Build the slides with XeLaTeX, which the metropolis theme needs for the Fira fonts:

```sh
cd slides && latexmk -xelatex slides.tex && latexmk -c
```

## Sources

Facts on the slides come from these pages, read on 06.11.2026:

| Source | Used for |
|---|---|
| [Iceberg table spec](https://iceberg.apache.org/spec/) | Goals, file system operations, metadata tree, manifests and manifest lists, optimistic concurrency and commit retry, snapshots, sequence numbers, scan planning, schema and partition evolution, delete formats, snapshot references, retention policy, row lineage, format versions 1-4 |
| [Branching and tagging](https://iceberg.apache.org/docs/latest/branching/) | Tags, branches, write-audit-publish, retention examples |
| [Spark queries](https://iceberg.apache.org/docs/latest/spark-queries/) | `VERSION AS OF` and `TIMESTAMP AS OF`, schema selection in time travel |
| [Performance](https://iceberg.apache.org/docs/latest/performance/) | Skipping manifests by partition ranges and data files by column bounds |
| [Configuration](https://iceberg.apache.org/docs/latest/configuration/) | Defaults of `history.expire.*`: 5 days, 1 snapshot, references kept forever; `write.format.default` (Parquet), `write.data.path`, `write.metadata.path`, `write.delete.mode` (copy-on-write) |
| [PyIceberg configuration](https://py.iceberg.apache.org/configuration/) | Catalog types supported from Python |
| [Wikipedia, "Apache Iceberg"](https://en.wikipedia.org/wiki/Apache_Iceberg) | Origin at Netflix in 2017, top-level project in May 2020, engines |
| [apache/iceberg releases](https://github.com/apache/iceberg/releases) | Iceberg 1.12.0 on 30.09.2026 |
| [Apache Parquet, "Overview"](https://parquet.apache.org/docs/overview/) | Parquet is a column-oriented data file format |
| [Pro Git, "Git Internals"](https://git-scm.com/book/en/v2/Git-Internals-Plumbing-and-Porcelain) | Blobs, trees, commits, references, and garbage collection in Git |
