"""Checks of src.prepare and of the table data/prepared/wine.csv that `dvc repro prepare` writes."""

import pandas as pd

from src import prepare
from src.get_data import RAW
from src.train import TARGET


def test_prepared_wines_are_complete_and_unique():
    raw_columns = pd.read_csv(RAW["red"], sep=";", nrows=0).columns
    data = pd.read_csv(prepare.PREPARED)
    assert list(data.columns) == [*raw_columns, "is_red"]
    assert data.notna().all().all()
    # data-v2 drops repeated rows, which could land in both the training and the test split.
    assert not data.duplicated().any()
    assert set(data["is_red"]) == {0, 1}
    # winequality.names: the median of expert grades on a scale from 0 to 10.
    assert data[TARGET].between(0, 10).all()


def test_prepare_marks_colors_and_drops_repeated_rows(tmp_path, monkeypatch):
    wine = "fixed acidity;quality\n7.4;5\n"
    raw = {"red": tmp_path / "red.csv", "white": tmp_path / "white.csv"}
    raw["red"].write_text(wine + "7.4;5\n7.8;6\n")
    raw["white"].write_text(wine)
    monkeypatch.setattr(prepare, "RAW", raw)
    monkeypatch.setattr(prepare, "PREPARED", tmp_path / "wine.csv")

    prepare.main()

    data = pd.read_csv(tmp_path / "wine.csv")
    # The white wine equals a red one in its measurements and differs in is_red, so it stays.
    assert data.to_dict("list") == {
        "fixed acidity": [7.4, 7.8, 7.4],
        "quality": [5, 6, 5],
        "is_red": [1, 1, 0],
    }
