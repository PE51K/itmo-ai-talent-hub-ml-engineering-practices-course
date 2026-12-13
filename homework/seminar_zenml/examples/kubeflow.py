"""The pipeline of seminar_zenml/pipeline.py written again for Kubeflow Pipelines, without ZenML.

Compiles the pipeline into a YAML file; the Kubeflow Pipelines UI or kfp.Client submits that file to
a cluster, with data_uri pointing to wine.csv in object storage.
"""

import argparse
import json

from kfp import compiler, dsl
from kfp.dsl import Dataset, Input, Metrics, Model, Output

from src.train import PARAMS, SEED, TEST_SIZE

# KFP runs the source of each function alone in a container of this image, where src/ is absent:
# split, build, and scores of src/ are written again inside the components, with their imports.
IMAGE = "python:3.14-slim"
PACKAGES = ["pandas==3.1.2", "scikit-learn==1.10.0"]


@dsl.component(base_image=IMAGE, packages_to_install=PACKAGES)
def split_data(
    data: Input[Dataset],
    test_size: float,
    seed: int,
    x_train: Output[Dataset],
    x_test: Output[Dataset],
    y_train: Output[Dataset],
    y_test: Output[Dataset],
):
    import pandas as pd
    from sklearn.model_selection import train_test_split

    table = pd.read_csv(data.path)
    parts = train_test_split(
        table.drop(columns="quality"), table["quality"], test_size=test_size, random_state=seed
    )
    # An output is a file at a path that KFP gives; the next component parses it again.
    for part, output in zip(parts, [x_train, x_test, y_train, y_test], strict=True):
        part.to_csv(output.path, index=False)


@dsl.component(base_image=IMAGE, packages_to_install=PACKAGES)
def train_model(
    x_train: Input[Dataset], y_train: Input[Dataset], params: str, seed: int, model: Output[Model]
):
    import json
    import pickle
    from pathlib import Path

    import pandas as pd
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import PolynomialFeatures, StandardScaler

    kwargs = json.loads(params)
    if kwargs.pop("model") == "random_forest":
        estimator = RandomForestRegressor(**kwargs, random_state=seed, n_jobs=-1)
    else:
        degree = kwargs.pop("degree")
        estimator = make_pipeline(
            PolynomialFeatures(degree, include_bias=False), StandardScaler(), Ridge(**kwargs)
        )
    estimator.fit(pd.read_csv(x_train.path), pd.read_csv(y_train.path)["quality"])
    with Path(model.path).open("wb") as f:
        pickle.dump(estimator, f)


@dsl.component(base_image=IMAGE, packages_to_install=PACKAGES)
def evaluate_model(
    model: Input[Model], x_test: Input[Dataset], y_test: Input[Dataset], metrics: Output[Metrics]
):
    import pickle
    from pathlib import Path

    import pandas as pd
    from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error

    with Path(model.path).open("rb") as f:
        estimator = pickle.load(f)
    y_true = pd.read_csv(y_test.path)["quality"]
    y_pred = estimator.predict(pd.read_csv(x_test.path))
    metrics.log_metric("rmse", round(root_mean_squared_error(y_true, y_pred), 4))
    metrics.log_metric("mae", round(mean_absolute_error(y_true, y_pred), 4))
    metrics.log_metric("r2", round(r2_score(y_true, y_pred), 4))


@dsl.pipeline(name="wine-quality")
def wine_quality(data_uri: str, params: str, test_size: float, seed: int):
    # A pod cannot read data/prepared/wine.csv on the laptop, so the pipeline takes it by URI.
    data = dsl.importer(artifact_uri=data_uri, artifact_class=Dataset)
    parts = split_data(data=data.output, test_size=test_size, seed=seed)
    model = train_model(
        x_train=parts.outputs["x_train"], y_train=parts.outputs["y_train"], params=params, seed=seed
    )
    evaluate_model(
        model=model.outputs["model"], x_test=parts.outputs["x_test"], y_test=parts.outputs["y_test"]
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", help="path of the YAML file to write")
    parser.add_argument("--model", choices=PARAMS["experiments"], default="random-forest")
    args = parser.parse_args()
    compiler.Compiler().compile(
        wine_quality,
        args.package,
        pipeline_parameters={
            # As a dict, the parameters compile with n_estimators: 100.0, and scikit-learn rejects a
            # float n_estimators; a JSON string keeps it an int.
            "params": json.dumps(PARAMS["experiments"][args.model]),
            "test_size": TEST_SIZE,
            "seed": SEED,
        },
    )
    print(f"Saved {args.package}")


if __name__ == "__main__":
    main()
