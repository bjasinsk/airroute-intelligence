import pandas as pd

df = pd.read_csv("zmapowany.csv", encoding="utf-8")


possible_rating_cols = [
    "Seat Comfort",
    "Cabin Staff Service",
    "Food & Beverages",
    "Inflight Entertainment",
    "Ground Service",
    "Wifi & Connectivity",
    "Value For Money",
    "Recommended",
]
result = (
    df.groupby("Airline")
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


for col in result.columns:
    if col not in ["Airline", "Review"]:
        result[col] = result[col].round(3)


result.to_csv("airlines_ocena.csv", index=False, encoding="utf-8")
