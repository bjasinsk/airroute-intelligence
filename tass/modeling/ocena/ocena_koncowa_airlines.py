import numpy as np
import pandas as pd

df = pd.read_csv("airlines_ocena.csv", encoding="utf-8")


def quick_score(row):
    scores = []

    for col in [
        "Seat Comfort",
        "Cabin Staff Service",
        "Value For Money",
        "Food & Beverages",
        "Inflight Entertainment",
        "Ground Service",
        "Wifi & Connectivity",
    ]:
        if col in row and pd.notna(row[col]):
            scores.append(row[col])

    if not scores:
        return np.nan

    score = np.mean(scores)

    if "Recommended" in row and pd.notna(row["Recommended"]):
        rec = max(row["Recommended"] / 100, 0.1)
        score *= rec

    if "Review" in row and pd.notna(row["Review"]) and row["Review"] < 10:
        score *= 0.8

    return round(score, 3)


# Stwórz ranking
ranking = pd.DataFrame(
    {
        "Airline": df["Airline"],
        "Final_Score": df.apply(quick_score, axis=1),
    }
)

ranking = ranking.sort_values("Final_Score", ascending=False)
ranking.to_csv("airlines_final_ranking_only.csv", index=False, encoding="utf-8")
