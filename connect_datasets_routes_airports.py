from datasets import load_dataset
import pandas as pd

def connect_datasets():
    airports_dataset = load_dataset("AWeirdDev/airports")
    airports_dataset_df = airports_dataset['train'].to_pandas()
    routes_dataset = pd.read_csv("data/europe_air_routes.csv")

    iata_from = routes_dataset["iata_from"].dropna().unique()
    iata_to = routes_dataset["iata_to"].dropna().unique()
    valid_airports_set = set(iata_from) | set(iata_to)

    print("LEN:", len(airports_dataset['train']["code"]))
    airports_information = airports_dataset_df[airports_dataset_df["code"].isin(valid_airports_set)]
    airports_information = airports_information.drop_duplicates(subset=["code"])
    
    airports_information.set_index("code", inplace=True)
    airports_information.to_csv("./data/airports_information.csv")

if __name__ == "__main__":
    connect_datasets()