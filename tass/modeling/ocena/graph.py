import warnings

import networkx as nx
import pandas as pd

warnings.filterwarnings("ignore")


def main():
    df = pd.read_csv("european_routes_with_matched_scores.csv", encoding="utf-8")
    G = nx.DiGraph()
    edge_count = 0

    for _, row in df.iterrows():  # krawedzie
        edge_attrs = {}

        if pd.notna(row.get("price")):
            edge_attrs["price"] = float(row["price"])

        if pd.notna(row.get("common_duration")):
            edge_attrs["time"] = float(row["common_duration"])

        days = ["day1", "day2", "day3", "day4", "day5", "day6", "day7"]
        for i, day in enumerate(days, 1):
            if day in df.columns:
                day_value = row[day]
                if isinstance(day_value, str):
                    edge_attrs[f"day{i}"] = day_value.lower() in ["yes", "true", "1"]
                else:
                    edge_attrs[f"day{i}"] = bool(day_value)

        if pd.notna(row.get("Route_Score")):
            edge_attrs["route_score"] = float(row["Route_Score"])

        if pd.notna(row.get("flights_per_week")):
            edge_attrs["flights_per_week"] = float(row["flights_per_week"])

        if edge_attrs:  # jesli mamy jakiekolwiek dane to dodajemy krawedz
            G.add_edge(str(row["iata_from"]).upper(), str(row["iata_to"]).upper(), **edge_attrs)
            edge_count += 1

    print(f" {edge_count} krawedzi ")
    print(f" {G.number_of_nodes()} wierzcholkow ")
    print(f"  {G.number_of_edges()} krawedzi ")

    # 5. statystyki
    print("\nStatystyki grafu:")
    print("- Lotniska z najwieksza liczba odlotow:")
    for node in sorted(G.out_degree, key=lambda x: x[1], reverse=True)[:10]:
        print(f"  {node[0]}: {node[1]} polaczen")

    print("\n- Lotniska z najwieksza liczba przylotow:")
    for node in sorted(G.in_degree, key=lambda x: x[1], reverse=True)[:10]:
        print(f"  {node[0]}: {node[1]} polaczen")

    # zapis
    nx.write_graphml(G, "airport_network.graphml")


if __name__ == "__main__":
    main()

# przykładowa wizualizacja
"""
try:
    print(f"\nTworze wizualizacje...")
    plt.figure(figsize=(15, 10))
    
    
    pos = nx.spring_layout(G, k=0.3, iterations=50)
    
    # Narysuj krawedzie
    nx.draw_networkx_edges(G, pos, alpha=0.3, edge_color='gray', width=0.5)
    
    # Narysuj wierzcholki (rozmiar zalezy od liczby polaczen)
    node_sizes = [G.degree(node) * 20 for node in G.nodes()]
    nx.draw_networkx_nodes(G, pos, node_size=node_sizes, 
                          node_color='lightblue', alpha=0.8)
    
    # Etykiety dla wazniejszych lotnisk
    important_nodes = [node for node, degree in G.degree() if degree > 10]
    nx.draw_networkx_labels(G, pos, labels={node: node for node in important_nodes},
                           font_size=8, font_family='sans-serif')
    
    plt.title(f"Siec lotnisk europejskich ({G.number_of_nodes()} lotnisk, {G.number_of_edges()} polaczen)")
    plt.axis('off')
    plt.tight_layout()
    plt.savefig('airport_network.png', dpi=300, bbox_inches='tight')
    print(f"Zapisano wizualizacje jako airport_network.png")
    plt.show()
    
except Exception as e:
    print(f"Nie udalo sie stworzyc wizualizacji: {e}")

    """
