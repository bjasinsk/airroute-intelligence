import ast
import csv

airlines = []

with open("routes.csv", "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        raw = row["airlineroutes"]

        try:
            # zamiana tekstu "[{...}, {...}]" na listę Pythonową
            airlineroutes = ast.literal_eval(raw)
        except Exception:
            continue

        for item in airlineroutes:
            name = item.get("carrier_name")
            if name:
                airlines.append(name)

# wypisanie wszystkich nazw linijka po linijce
for a in airlines:
    print(a)
