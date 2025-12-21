import numpy as np
import pandas as pd

# Tworzę przykładowe dane
data = {
    "Airline": ["Ryanair", "Ryanair", "Ryanair", "Ryanair", "Lufthansa", "Lufthansa"],
    "Seat Comfort": [4, 3, 5, np.nan, 5, 4],
    "Cabin Staff Service": [3, 4, 5, 3, 5, 4],
    "Food & Beverages": [np.nan, 2, 4, 3, 5, 4],
    "Recommended": ["yes", "yes", "no", "yes", "yes", "yes"],
}

df = pd.DataFrame(data)
print(" PRZYKlADOWE DANE:")
print(df)
print("\n" + "=" * 60)

# Grupowanie po Airline
result = (
    df.groupby("Airline")
    .agg(
        {
            "Seat Comfort": lambda x: x.mean(skipna=True),  # mean() automatycznie ignoruje NaN
            "Cabin Staff Service": "mean",
            "Food & Beverages": "mean",
            "Recommended": lambda x: (x == "yes").mean() * 100,
        }
    )
    .reset_index()
)

print("\ WYNIK GRUPOWANIA:")
print(result)
print("\n" + "=" * 60)

# Sprawdź jak działa mean() z NaN
print("\n SZCZEGolOWE OBLICZENIA:")
for airline in ["Ryanair", "Lufthansa"]:
    print(f"\n{airline}:")
    subset = df[df["Airline"] == airline]

    for col in ["Seat Comfort", "Cabin Staff Service", "Food & Beverages"]:
        values = subset[col].dropna()  # usuwamy NaN
        print(f"  {col}: {list(values)} -> srednia: {values.mean():.2f}")

    rec_values = subset["Recommended"]
    rec_percent = (rec_values == "yes").mean() * 100
    print(f"  Recommended: {list(rec_values)} -> {rec_percent:.1f}%")
