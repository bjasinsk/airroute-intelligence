from pathlib import Path

import pandas as pd
import typer

from tass.config import PROCESSED_DATA_DIR, RAW_DATA_DIR

app = typer.Typer()


@app.command()
def main(
    input_path: Path = RAW_DATA_DIR / "az.xlsx",
    output_path: Path = PROCESSED_DATA_DIR / "az.csv",
):
    df = pd.read_excel(input_path, encoding="utf-8")
    df.to_csv(output_path, index=False, encoding="utf-8")


if __name__ == "__main__":
    app()
