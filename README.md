# ML engineering practices, ITMO AI Talent Hub, 2026

The repository has the course homework project in [`homework/`](homework/README.md) and the seminar pitch "Apache Iceberg: table versions and time travel" in [`seminar_iceberg/`](seminar_iceberg/README.md). Each folder has its own README, and its commands run from that folder.

Homeworks 1-6 develop one project, a regression of UCI Wine Quality scores; the course grades homework N at the git tag `hw-N`, and the report is `homework/reports/hw-N.md`. With [uv](https://docs.astral.sh/uv/) installed, these commands install the project, run the [DVC](https://dvc.org/) pipeline that downloads and prepares the data and trains and scores the model set in `homework/params.yaml`, check the code, and compare three models in [MLflow](https://mlflow.org/):

```sh
cd homework
uv sync --locked
uv run dvc repro
uv run pre-commit run --all-files
uv run python -m src.experiments
```

[`homework/README.md`](homework/README.md) explains each command, and [`homework/data/README.md`](homework/data/README.md) has the dataset source, license, and columns.
