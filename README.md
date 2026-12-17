# ML engineering practices, ITMO AI Talent Hub, 2026

The repository has the course homework project in [`homework/`](homework/README.md), and its commands run from that folder.

Homeworks 1-6 develop one project, a regression of UCI Wine Quality scores; the course grades homework N at the git tag `hw-N`, and the report is `homework/reports/hw-N.md`. With [uv](https://docs.astral.sh/uv/) installed, these commands install the project, run the [DVC](https://dvc.org/) pipeline that downloads and prepares the data and trains and scores the model set in `homework/params.yaml`, check the code, run the tests, and compare three models in [MLflow](https://mlflow.org/):

```sh
cd homework
uv sync --locked
uv run dvc repro
uv run pre-commit run --all-files
uv run pytest
uv run python -m src.experiments
```

GitLab CI in [`.gitlab-ci.yml`](.gitlab-ci.yml) runs the checks, the tests, and a short training on every push and registers the model in GitLab; [the last pipeline on `main`](http://gitlab.localhost:8929/root/itmo-ai-talent-hub-ml-engineering-practices-course/-/pipelines/main/latest) runs on a self-managed GitLab on the author's Mac. [`homework/README.md`](homework/README.md) explains each command, and [`homework/data/README.md`](homework/data/README.md) has the dataset source, license, and columns.
