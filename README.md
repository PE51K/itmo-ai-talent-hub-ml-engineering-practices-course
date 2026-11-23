# ML engineering practices, ITMO AI Talent Hub, 2026

The repository has the course homework project in [`homework/`](homework/README.md) and the seminar pitch "Apache Iceberg: table versions and time travel" in [`seminar_iceberg/`](seminar_iceberg/README.md). Each folder has its own README, and its commands run from that folder.

Homeworks 1-6 develop one project, a regression of UCI Wine Quality scores; the course grades homework N at the git tag `hw-N`, and the report is `homework/reports/hw-N.md`. With [uv](https://docs.astral.sh/uv/) installed, these commands install the project, download the data, check the code, and train the model:

```sh
cd homework
uv sync --locked
uv run python -m src.get_data
uv run pre-commit run --all-files
uv run python -m src.train
```

[`homework/README.md`](homework/README.md) has the dataset source and license and explains each command.
