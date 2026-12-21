"""Retrieve the original workbook from the official, attributed UCI source."""
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlretrieve
from zipfile import ZipFile
import hashlib
import shutil

ROOT = Path(__file__).resolve().parents[1]
URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
TARGET = ROOT / "data/raw/Online Retail.xlsx"

def main():
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    if not TARGET.exists():
        with TemporaryDirectory() as temp:
            archive = Path(temp) / "retail.zip"
            urlretrieve(URL, archive)
            with ZipFile(archive) as z:
                with z.open("Online Retail.xlsx") as src, TARGET.open("wb") as dest:
                    shutil.copyfileobj(src, dest)
    print(f"{TARGET.name}: {TARGET.stat().st_size:,} bytes")
    print("SHA256:", hashlib.sha256(TARGET.read_bytes()).hexdigest())

if __name__ == "__main__":
    main()
