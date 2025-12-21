import pandas as pd

# Wczytanie obu plików CSV
plik1 = pd.read_csv("routes_final_ranking.csv")
plik2 = pd.read_csv("routes.csv")

print(plik1.columns)

# Upewniamy się, że nazwy kolumn się zgadzają
plik1 = plik1.rename(columns={"from": "Origin_IATA", "to": "Destination_IATA"})
plik2 = plik2.rename(columns={"from": "iata_from", "to": "iata_to"})

# Tworzymy zestaw par (origin, destination) z pliku1 dla szybkiego sprawdzania
pary_plik1 = set(zip(plik1["origin_iata"], plik1["destination_iata"]))

# Sprawdzamy, które pary z pliku2 są w pliku1
plik2["czy_w_plik1"] = plik2.apply(lambda row: (row["origin_iata"], row["destination_iata"]) in pary_plik1, axis=1)

# Wyświetlamy ile par się powtarza
ile_powtorzen = plik2["czy_w_plik1"].sum()
print(f"Liczba powtarzających się par: {ile_powtorzen}")

# Jeśli chcesz, możesz zapisać wynik do nowego pliku CSV
plik2.to_csv("plik2_z_wynikiem.csv", index=False)
