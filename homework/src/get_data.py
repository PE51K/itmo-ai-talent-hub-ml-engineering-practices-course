"""Download the UCI Wine Quality dataset into data/raw/ and check the files by SHA-256."""

import hashlib
import io
import urllib.request
import zipfile
from pathlib import Path

URL = "https://archive.ics.uci.edu/static/public/186/wine+quality.zip"
# SHA-256 of winequality-<color>.csv in the archive at URL, downloaded on 21.11.2026.
SHA256 = {
    "red": "4a402cf041b025d4566d954c3b9ba8635a3a8a01e039005d97d6a710278cf05e",
    "white": "76c3f809815c17c07212622f776311faeb31e87610d52c26d87d6e361b169836",
}
RAW = {color: Path(f"data/raw/winequality-{color}.csv") for color in SHA256}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    missing = []
    for color, path in RAW.items():
        if path.exists() and sha256(path.read_bytes()) == SHA256[color]:
            print(f"{path}: present, SHA-256 matches")
        else:
            missing.append(color)
    if not missing:
        return

    print(f"Downloading {URL}")
    with urllib.request.urlopen(URL, timeout=60) as response:
        archive = zipfile.ZipFile(io.BytesIO(response.read()))
    for color in missing:
        path = RAW[color]
        data = archive.read(path.name)
        digest = sha256(data)
        if digest != SHA256[color]:
            raise SystemExit(f"{path.name}: SHA-256 {digest}, expected {SHA256[color]}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        rows = data.count(b"\n") - 1
        print(f"{path}: {rows} rows, SHA-256 matches")


if __name__ == "__main__":
    main()
