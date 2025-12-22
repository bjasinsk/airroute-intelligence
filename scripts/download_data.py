"""Extract airline and routes datasets.

Run with: uv run download-data
"""

import sys
from zipfile import ZipFile

import requests

from tass.config import RAW_DATA_DIR

DATASETS = {
    "a-z-airline-reviews.zip": "rosemeenshaikh/a-z-airline-reviews",
    "european-airlines-routes.zip": "lunthu/european-airlines-routes",
}


def main():
    data_dir = RAW_DATA_DIR
    data_dir.mkdir(parents=True, exist_ok=True)

    print(f"Data directory: {data_dir}\n")

    for zipfile_name, dataset_id in DATASETS.items():
        zip_path = data_dir / zipfile_name
        extract_dir = data_dir / zipfile_name.replace(".zip", "")
        name = zipfile_name.replace(".zip", "")

        if extract_dir.exists():
            print(f"{name} already extracted")
            continue

        if not zip_path.exists():
            print(f"Downloading {zipfile_name}...")
            try:
                response = requests.get(f"https://www.kaggle.com/api/v1/datasets/download/{dataset_id}")
                response.raise_for_status()
                with open(zip_path, "wb") as f:
                    f.write(response.content)
                print(f"Downloaded {zipfile_name}")
            except Exception as e:
                print(f"Error downloading: {e}", file=sys.stderr)
                print(f"Please download manually from Kaggle: {dataset_id}")
                continue

        try:
            print(f"Extracting {name}...")
            extract_dir.mkdir(parents=True, exist_ok=True)
            with ZipFile(zip_path) as z:
                z.extractall(extract_dir)
            print("Done\n")
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

    print("Complete")


if __name__ == "__main__":
    main()

"""
uv run download-data
"""
