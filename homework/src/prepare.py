"""Join the red and white wine files of data/raw/ into one table with an is_red column."""

from pathlib import Path

import pandas as pd

from src.get_data import RAW

PREPARED = Path("data/prepared/wine.csv")


def main():
    frames = [pd.read_csv(p, sep=";").assign(is_red=int(c == "red")) for c, p in RAW.items()]
    data = pd.concat(frames, ignore_index=True)
    # A repeated row can land in both the training and the test split of src.train.
    duplicated = data.duplicated()
    data = data[~duplicated]
    PREPARED.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(PREPARED, index=False)
    print(f"{PREPARED}: {len(data)} rows, {duplicated.sum()} repeated rows dropped")


if __name__ == "__main__":
    main()
