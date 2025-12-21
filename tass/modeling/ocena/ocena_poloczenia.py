import pandas as pd

# Wczytaj dane
df = pd.read_csv("zmapowany.csv", encoding="utf-8")

# Grupowanie według połączeń (pary lotnisk)
result_routes = (
    df.groupby(["Origin_IATA", "Destination_IATA"])
    .agg(
        {
            "Seat Comfort": "mean",
            "Cabin Staff Service": "mean",
            "Food & Beverages": "mean",
            "Inflight Entertainment": "mean",
            "Ground Service": "mean",
            "Wifi & Connectivity": "mean",
            "Value For Money": "mean",
            "Recommended": lambda x: (x == "yes").mean() * 100,
            "Review": "count",  # liczba recenzji dla tego połączenia
        }
    )
    .reset_index()
)

# Zaokrąglij wartości do 3 miejsc po przecinku (oprócz kolumn identyfikacyjnych)
for col in result_routes.columns:
    if col not in ["Origin_IATA", "Destination_IATA", "Review"]:
        result_routes[col] = result_routes[col].round(3)

# Zapisz do pliku CSV
result_routes.to_csv("polaczenia_ocena.csv", index=False, encoding="utf-8")

print(f" Obliczono statystyki dla {len(result_routes)} unikalnych polaczen")
