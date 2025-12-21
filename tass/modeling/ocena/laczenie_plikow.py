import pandas as pd

# Wczytaj dane
df_routes = pd.read_csv("routes.csv", encoding="utf-8")
df_scores = pd.read_csv("routes_final_ranking.csv", encoding="utf-8")

print(f"Wczytano {len(df_routes)} tras")
print(f"Wczytano {len(df_scores)} ocen")

scores_dict = {}
for _, row in df_scores.iterrows():
    key = (row["Origin_IATA"], row["Destination_IATA"])
    scores_dict[key] = row["Route_Score"]
print("slownik")


df_routes["Route_Score"] = None


matched_count = 0
for idx, row in df_routes.iterrows():
    route_key = (row["iata_from"], row["iata_to"])

    if route_key in scores_dict:
        df_routes.at[idx, "Route_Score"] = scores_dict[route_key]
        matched_count += 1

    # Opcjonalnie: pokazuj postęp
    if idx % 1000 == 0:
        print(f"Przetworzono {idx}/{len(df_routes)} tras...")

print(f"\n Znaleziono dopasowan: {matched_count}/{len(df_routes)} ({(matched_count / len(df_routes) * 100):.1f}%)")

# Zapisz wynik
output_file = "european_routes_with_matched_scores.csv"
df_routes.to_csv(output_file, index=False, encoding="utf-8")
print(f" Zapisano do: {output_file}")
