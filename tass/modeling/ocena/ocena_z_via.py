import pandas as pd

# Wczytaj dane
df = pd.read_csv("zmapowany.csv", encoding="utf-8")

# 1. Grupowanie dla par Origin → Via
result_origin_via = (
    df.groupby(["Origin_IATA", "Via_IATA"])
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
            "Review": "count",
        }
    )
    .reset_index()
)


result_via_destination = (
    df.groupby(["Via_IATA", "Destination_IATA"])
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
            "Review": "count",
        }
    )
    .reset_index()
)


result_combined = pd.concat([result_origin_via, result_via_destination], ignore_index=True)

for col in result_combined.columns:
    if col not in ["Origin_IATA", "Destination_IATA", "Via_IATA", "Review"]:
        result_combined[col] = result_combined[col].round(3)


result_combined.to_csv("wszystkie_pary_polaczenia.csv", index=False, encoding="utf-8")

print(f"   - {len(result_origin_via)} par Origin Via")
print(f"   - {len(result_via_destination)} par Via Destination")
print(f"   - Razem: {len(result_combined)} par w jednym pliku")
