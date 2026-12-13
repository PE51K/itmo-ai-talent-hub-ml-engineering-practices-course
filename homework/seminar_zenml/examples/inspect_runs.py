"""Print the last 5 runs of wine_quality with their stacks, and the steps of the newest one."""

from zenml.client import Client


def main():
    runs = Client().list_pipeline_runs(pipeline="wine_quality", sort_by="desc:created", size=5)
    if not runs.items:
        print("wine_quality has no runs: run python -m seminar_zenml.pipeline first")
        return
    for run in runs.items:
        print(f"{run.name}: stack {run.stack.name}, {run.status}")

    run = runs.items[0]
    print(f"\nSteps of {run.name}:")
    for name, step in run.steps.items():
        outputs = ", ".join(f"{k} version {a.version}" for k, a in step.regular_outputs.items())
        print(f"{name}: {step.status}, outputs {outputs}")

    # load() reads the artifact from the artifact store with the materializer that saved it.
    model = run.steps["train_model"].regular_outputs["model"].load()
    metrics = run.steps["evaluate_model"].regular_outputs["metrics"].load()
    print(f"\nmodel: {model}\nmetrics: {metrics}")


if __name__ == "__main__":
    main()
