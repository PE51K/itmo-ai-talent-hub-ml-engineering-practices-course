"""Checks of the split and of the train model of params.yaml on data/prepared/wine.csv."""

import math

import pandas as pd
import pytest
from sklearn.dummy import DummyRegressor
from sklearn.metrics import root_mean_squared_error

from src.prepare import PREPARED
from src.train import PARAMS, TEST_SIZE, build, split


@pytest.fixture(scope="module")
def data():
    return pd.read_csv(PREPARED)


def test_split_is_reproducible_and_disjoint(data):
    x_train, x_test, _, _ = split(data)
    assert x_train.index.equals(split(data)[0].index)
    assert x_train.index.intersection(x_test.index).empty
    # train_test_split rounds the number of test rows up.
    assert len(x_test) == math.ceil(len(data) * TEST_SIZE)


def test_model_beats_training_mean(data):
    x_train, x_test, y_train, y_test = split(data)
    model = build(PARAMS["train"]).fit(x_train, y_train)
    mean = DummyRegressor().fit(x_train, y_train)
    rmse = root_mean_squared_error(y_test, model.predict(x_test))
    assert rmse < root_mean_squared_error(y_test, mean.predict(x_test))


def test_unknown_model_stops_training():
    with pytest.raises(ValueError, match="'gradient_boosting' in params.yaml"):
        build({"model": "gradient_boosting"})
