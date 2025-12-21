import numpy as np
import pandas as pd

# Wczytaj dane o połączeniach
df = pd.read_csv("polaczenia_ocena.csv", encoding="utf-8")

print(f"Wczytano dane dla {len(df)} polaczen lotniczych")


def calculate_route_score(row):
    scores = []

    rating_cols = [
        "Seat Comfort",
        "Cabin Staff Service",
        "Food & Beverages",
        "Inflight Entertainment",
        "Ground Service",
        "Wifi & Connectivity",
        "Value For Money",
    ]

    for col in rating_cols:
        if col in row and pd.notna(row[col]):
            scores.append(row[col])

    if not scores:
        return np.nan

    score = np.mean(scores)
    return round(score, 3)


df["Route_Score"] = df.apply(calculate_route_score, axis=1)

df_sorted = df.sort_values("Route_Score", ascending=False)

df_sorted.to_csv(
    "routes_final_ranking.csv",
    columns=["Origin_IATA", "Destination_IATA", "Route_Score"],
    index=False,
    encoding="utf-8",
)
