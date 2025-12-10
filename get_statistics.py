import pandas as pd
import matplotlib.pyplot as plt
import os
import geopandas as gpd
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from shapely import wkt

REVIEWS_PATH = "./data/Airline_Reviews_Combined.xlsx"
ROUTES_PATH = "./data/europe_air_routes.csv"


def reviews_flights_over_years():
    df = pd.read_excel(REVIEWS_PATH, engine='openpyxl')
    df['Year'] = df['Date Flown'].str.extract(r'(\d{4})')
    year_counts = df['Year'].value_counts().sort_index()

    plt.figure(figsize=(8, 5))
    year_counts.plot(kind='bar')
    plt.xlabel('Lata w których odbyto loty z wystawionych recencji')
    plt.ylabel('Liczba lotów')
    plt.title('Ilość lotów z wystawionych recencji na przestrzeni lat')
    plt.tight_layout()
    os.makedirs("data_statistics", exist_ok=True)
    plt.savefig("data_statistics/wykres_recenzje_loty_lata.png")
    plt.show()


def last_flight_on_routes():
    df = pd.read_csv(ROUTES_PATH)
    df['Year'] = pd.to_datetime(df['last_flight'], format='%m/%d/%Y').dt.year
    years_last_flight = df['Year'].value_counts().sort_index()

    plt.figure(figsize=(10, 6))
    years_last_flight.plot(kind='bar')
    plt.xlabel('Rok ostatniego lotu danego połączenia lotniczego')
    plt.ylabel('Liczba połączeń lotniczych')
    plt.title('Lata w których odbędą się ostatnie loty w zbiorze z połączeniami lotniczymi')
    plt.tight_layout()
    os.makedirs("data_statistics", exist_ok=True)
    plt.savefig("data_statistics/wykres_lata_ostatnich_lotow.png")
    plt.show()


def vizualize_airports():
    df = gpd.read_file("./data/airports_information.csv")
    df['location'] = df['location'].apply(wkt.loads)
    gfd = gpd.GeoDataFrame(df, geometry='location')

    fig = plt.figure(figsize=(15, 10))
    ax = plt.axes(projection=ccrs.PlateCarree())
    ax.set_global()
    ax.add_feature(cfeature.LAND, color='lightgray')
    ax.add_feature(cfeature.OCEAN, color='lightblue')
    ax.add_feature(cfeature.BORDERS, linewidth=0.5, edgecolor='gray')
    ax.add_feature(cfeature.COASTLINE, linewidth=0.5)

    lons = gfd.geometry.x
    lats = gfd.geometry.y
    ax.scatter(lons, lats, color='blue', s=10, transform=ccrs.PlateCarree(), label='Lotniska')
    plt.title('Mapa rozważanych lotnisk')
    plt.tight_layout()
    os.makedirs("data_statistics", exist_ok=True)
    plt.savefig("data_statistics/lotniska_na_mapie.png")
    plt.show()


def save_summary_statistics():
    routes_df = pd.read_csv(ROUTES_PATH)
    number_of_routes = len(routes_df)

    avg_route_duration = round(routes_df['common_duration'].dropna().mean(), 2)
    airports_df = pd.read_csv("./data/airports_information.csv")
    number_of_airports = airports_df['location'].nunique()

    summary = {
        "Liczba rozważanych połączeń lotniczych": [number_of_routes],
        "Średni czas trwania połączenia lotniczego (minuty)": [avg_route_duration],
        "Liczba rozważanych lotnisk": [number_of_airports]
    }

    summary_df = pd.DataFrame(summary)
    os.makedirs("data_statistics", exist_ok=True)
    summary_df.to_csv("data_statistics/zbiorcze_statystyki_loty_lotniska.csv", index=False)


if __name__ == "__main__":
    reviews_flights_over_years()
    last_flight_on_routes()
    vizualize_airports()
    save_summary_statistics()