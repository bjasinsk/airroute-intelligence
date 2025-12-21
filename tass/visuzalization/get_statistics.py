from pathlib import Path

import cartopy.crs as ccrs
import cartopy.feature as cfeature
from datasets import load_dataset
import geopandas as gpd
from loguru import logger
import matplotlib.pyplot as plt
import pandas as pd
from shapely import wkt

from tass.config import INTERIM_DATA_DIR, RAW_DATA_DIR, REPORTS_DIR

# Input
REVIEWS_PATH = RAW_DATA_DIR / "a-z-airline-reviews" / "Airline_Reviews_Combined.xlsx"
ROUTES_PATH = RAW_DATA_DIR / "european-airlines-routes" / "europe_air_routes.csv"
AIRPORTS_INFORMATION = INTERIM_DATA_DIR / "airports_information.csv"
EU_AIR_ROUTES = RAW_DATA_DIR / "european-airlines-routes" / "europe_air_routes.csv"
# Output
PLOTS_DIR = REPORTS_DIR / "figures"
AIRPORTS_INFORMATION = INTERIM_DATA_DIR / "airports_information.csv"


def connect_datasets_routes_airports(routes_path: Path = EU_AIR_ROUTES, output_path: Path = AIRPORTS_INFORMATION):
    if output_path.exists():
        logger.info(f"Plik {output_path} już istnieje")
        return

    airports_dataset = load_dataset("AWeirdDev/airports")
    airports_dataset_df = airports_dataset["train"].to_pandas()
    routes_dataset = pd.read_csv(routes_path)

    iata_from = routes_dataset["iata_from"].dropna().unique()
    iata_to = routes_dataset["iata_to"].dropna().unique()
    valid_airports_set = set(iata_from) | set(iata_to)

    logger.info(f"LEN: {len(airports_dataset['train']['code'])}")
    airports_information = airports_dataset_df[airports_dataset_df["code"].isin(valid_airports_set)]
    airports_information = airports_information.drop_duplicates(subset=["code"])

    airports_information.set_index("code", inplace=True)
    airports_information.to_csv(output_path)
    logger.info(f"Zapisano do: {output_path}")
    logger.info(f"Liczba wpisów: {len(airports_information)}")
    logger.info(f"Przykładowe dane: {airports_information.head()}")


def reviews_flights_over_years():
    df = pd.read_excel(REVIEWS_PATH, engine="openpyxl")
    df["Year"] = df["Date Flown"].str.extract(r"(\d{4})")
    year_counts = df["Year"].value_counts().sort_index()

    plt.figure(figsize=(8, 5))
    year_counts.plot(kind="bar")
    plt.xlabel("Lata w których odbyto loty z wystawionych recencji")
    plt.ylabel("Liczba lotów")
    plt.title("Ilość lotów z wystawionych recencji na przestrzeni lat")
    plt.tight_layout()
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    plt.savefig(PLOTS_DIR / "wykres_recenzje_loty_lata.png")
    plt.show()


def last_flight_on_routes():
    df = pd.read_csv(ROUTES_PATH)
    df["Year"] = pd.to_datetime(df["last_flight"], format="%m/%d/%Y").dt.year
    years_last_flight = df["Year"].value_counts().sort_index()

    plt.figure(figsize=(10, 6))
    years_last_flight.plot(kind="bar")
    plt.xlabel("Rok ostatniego lotu danego połączenia lotniczego")
    plt.ylabel("Liczba połączeń lotniczych")
    plt.title("Lata w których odbędą się ostatnie loty w zbiorze z połączeniami lotniczymi")
    plt.tight_layout()
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    plt.savefig(PLOTS_DIR / "wykres_lata_ostatnich_lotow.png")
    plt.show()


def vizualize_airports():
    df = gpd.read_file(AIRPORTS_INFORMATION)
    df["location"] = df["location"].apply(wkt.loads)
    gfd = gpd.GeoDataFrame(df, geometry="location")

    fig = plt.figure(figsize=(15, 10))  # noqa: F841
    ax = plt.axes(projection=ccrs.PlateCarree())
    ax.set_global()
    ax.add_feature(cfeature.LAND, color="lightgray")
    ax.add_feature(cfeature.OCEAN, color="lightblue")
    ax.add_feature(cfeature.BORDERS, linewidth=0.5, edgecolor="gray")
    ax.add_feature(cfeature.COASTLINE, linewidth=0.5)

    lons = gfd.geometry.x
    lats = gfd.geometry.y
    ax.scatter(lons, lats, color="blue", s=10, transform=ccrs.PlateCarree(), label="Lotniska")
    plt.title("Mapa rozważanych lotnisk")
    plt.tight_layout()
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    plt.savefig(PLOTS_DIR / "lotniska_na_mapie.png")
    plt.show()


def save_summary_statistics():
    routes_df = pd.read_csv(ROUTES_PATH)
    number_of_routes = len(routes_df)

    avg_route_duration = round(routes_df["common_duration"].dropna().mean(), 2)
    airports_df = pd.read_csv(AIRPORTS_INFORMATION)
    number_of_airports = airports_df["location"].nunique()

    summary = {
        "Liczba rozważanych połączeń lotniczych": [number_of_routes],
        "Średni czas trwania połączenia lotniczego (minuty)": [avg_route_duration],
        "Liczba rozważanych lotnisk": [number_of_airports],
    }

    summary_df = pd.DataFrame(summary)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    summary_df.to_csv(REPORTS_DIR / "zbiorcze_statystyki_loty_lotniska.csv", index=False)


if __name__ == "__main__":
    connect_datasets_routes_airports()
    reviews_flights_over_years()
    last_flight_on_routes()
    vizualize_airports()
    save_summary_statistics()

"""
uv run tass/visuzalization/get_statistics.py
"""
