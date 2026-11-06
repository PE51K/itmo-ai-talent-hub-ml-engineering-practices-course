# Seminar pitch: Apache Iceberg, table versions and time travel

The pitch explains how Apache Iceberg keeps every committed state of a table as a snapshot and how a reader returns to an earlier snapshot by its ID, a timestamp, or a tag or branch name. The assigned topic is "Apache Iceberg: версии таблиц и time travel"; Gregory Matsnev presents it on 23.11.2026, with a limit of 15 minutes. The pitch has no code and no live demonstration; the lab is for preparation.

| File | Content |
|---|---|
| [`slides/slides.tex`](slides/slides.tex) | A title slide and 10 slides, beamer with the metropolis theme |
| [`slides/slides.pdf`](slides/slides.pdf) | The compiled slides |
| [`notes.md`](notes.md) | What to say on each slide, with time estimates and answers to expected questions |
| [`lab/`](lab/README.md) | Docker Compose setup with Spark and an Iceberg REST catalog; SQL files that check the claims of slides 3-9 |

Build the slides with XeLaTeX, which the metropolis theme needs for the Fira fonts:

```sh
cd slides && latexmk -xelatex slides.tex && latexmk -c
```

## Sources

Facts on the slides come from these pages, read on 06.11.2026:

| Source | Used for |
|---|---|
| [Iceberg table spec](https://iceberg.apache.org/spec/) | Goals, metadata tree, optimistic concurrency, snapshots, sequence numbers, snapshot references, retention policy, row lineage, format versions 1-4 |
| [Branching and tagging](https://iceberg.apache.org/docs/latest/branching/) | Tags, branches, write-audit-publish, retention examples |
| [Spark queries](https://iceberg.apache.org/docs/latest/spark-queries/) | `VERSION AS OF` and `TIMESTAMP AS OF`, schema selection in time travel |
| [Configuration](https://iceberg.apache.org/docs/latest/configuration/) | Defaults of `history.expire.*`: 5 days, 1 snapshot, references kept forever |
| [PyIceberg configuration](https://py.iceberg.apache.org/configuration/) | Catalog types supported from Python |
| [Wikipedia, "Apache Iceberg"](https://en.wikipedia.org/wiki/Apache_Iceberg) | Origin at Netflix in 2017, Apache donation in November 2018, top-level project in May 2020, engines |
| [apache/iceberg releases](https://github.com/apache/iceberg/releases), [apache/iceberg-python releases](https://github.com/apache/iceberg-python/releases) | Iceberg 1.12.0 on 30.09.2026, PyIceberg 0.12.0 on 01.09.2026 |
