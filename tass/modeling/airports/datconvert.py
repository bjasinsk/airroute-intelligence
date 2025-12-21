from loguru import logger
import pandas as pd

from tass.config import INTERIM_DATA_DIR, RAW_DATA_DIR

COLUMN_NAMES = [
    "Airport_ID",
    "Name",
    "City",
    "Country",
    "IATA",
    "ICAO",
    "Latitude",
    "Longitude",
    "Altitude",
    "Timezone",
    "DST",
    "Tz_database_timezone",
    "Type",
    "Source",
]


def main():
    df = pd.read_csv(RAW_DATA_DIR / "airports.dat", names=COLUMN_NAMES, header=None, encoding="utf-8")
    logger.info("Plik wczytany. Pierwsze wiersze:")
    logger.info(df.head())
    logger.info("\n")

    df_clean = df.copy()
    df_clean["IATA"] = df_clean["IATA"].replace("\\N", pd.NA)
    df_clean["City"] = df_clean["City"].replace("", pd.NA)
    df_clean = df_clean.dropna(subset=["City", "IATA"])

    df_final = df_clean[["Name", "City", "Country", "IATA"]].copy()

    # 4. Zapis do nowego pliku CSV
    output_filename = INTERIM_DATA_DIR / "lotniska_miasto_iata.csv"
    df_final.to_csv(output_filename, index=False, encoding="utf-8")
    logger.info(f" Zapisano do: {output_filename}")
    logger.info(f"   Liczba wpisów: {len(df_final)}")
    logger.info("   Przykładowe dane:")
    logger.info(df_final.head(20))


if __name__ == "__main__":
    main()
