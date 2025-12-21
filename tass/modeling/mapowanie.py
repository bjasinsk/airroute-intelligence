from dataclasses import dataclass
import re

from loguru import logger
import pandas as pd
from unidecode import unidecode

from tass.config import INTERIM_DATA_DIR, PROCESSED_DATA_DIR, RAW_DATA_DIR


@dataclass
class Globals:
    CITY_TO_IATA: dict
    NAME_TO_IATA_NORM: dict
    IATA_CODES: set


def to_ascii_smart(text: str) -> str:
    return unidecode(text)


def to_iata_code(city_or_code, city_to_iata_norm, name_to_iata_norm, iata_codes):
    city_or_code_clean = to_ascii_smart(city_or_code.lower().strip())

    if city_or_code.upper() in iata_codes:
        return city_or_code.upper()

    if city_or_code_clean in city_to_iata_norm:
        return city_to_iata_norm[city_or_code_clean]

    for name, iata in name_to_iata_norm.items():
        if city_or_code_clean in to_ascii_smart(name):
            return iata

    return None


def split_route(route_str):
    if not isinstance(route_str, str):
        return None, None, None

    via_part = None

    via_match_brackets = re.search(r"\[via (.*?)\]", route_str, flags=re.IGNORECASE)
    if via_match_brackets:
        via_part = via_match_brackets.group(1).strip()

    if via_part is None:
        via_match_plain = re.search(r"\bvia\s+([A-Za-z\s\-]+)$", route_str.strip(), flags=re.IGNORECASE)
        if via_match_plain:
            via_part = via_match_plain.group(1).strip()

            route_str = re.sub(r"\bvia\s+[A-Za-z\s\-]+$", "", route_str, flags=re.IGNORECASE).strip()

    route_clean = re.sub(r"\[.*?\]", "", route_str).strip()

    parts = [p.strip() for p in route_clean.split(" to ")]

    origin = parts[0] if len(parts) >= 1 else None
    destination = parts[1] if len(parts) >= 2 else None

    return origin, destination, via_part


def convert_parts_to_iata(origin, destination, via, globals: Globals):
    origin_i = (
        to_iata_code(origin, globals.CITY_TO_IATA, globals.NAME_TO_IATA_NORM, globals.IATA_CODES) if origin else None
    )
    destination_i = (
        to_iata_code(destination, globals.CITY_TO_IATA, globals.NAME_TO_IATA_NORM, globals.IATA_CODES)
        if destination
        else None
    )
    via_i = to_iata_code(via, globals.CITY_TO_IATA, globals.NAME_TO_IATA_NORM, globals.IATA_CODES) if via else None

    # Zbieramy nierozpoznane elementy
    unmatched = []
    if origin and origin_i is None:
        unmatched.append(origin)
    if destination and destination_i is None:
        unmatched.append(destination)
    if via and via_i is None:
        unmatched.append(via)

    return origin_i, destination_i, via_i, unmatched


def main():
    airports_europe = pd.read_csv(RAW_DATA_DIR / "az.csv")
    routes = airports_europe[["Route"]].copy()
    airports = pd.read_csv(INTERIM_DATA_DIR / "lotniska_miasto_iata.csv")

    # Normalizacja nazw miast w airports
    airports["city"] = airports["City"].astype(str).str.lower().str.strip()
    airports["name"] = airports["Name"].astype(str).str.lower().str.strip()
    airports["iata"] = airports["IATA"].astype(str).str.upper().str.strip()

    # Przygotowanie kluczy i wartości IATA
    city_to_iata = airports.set_index("city")["iata"].to_dict()
    city_to_iata = dict()
    for k, v in city_to_iata.items():
        city_to_iata[to_ascii_smart(k)] = v
    name_to_iata = airports.set_index("name")["iata"].to_dict()
    name_to_iata_norm = dict()
    for k, v in name_to_iata.items():
        name_to_iata_norm[to_ascii_smart(k)] = v
    iata_codes = set(airports["iata"].tolist())

    GLOBALS = Globals(city_to_iata, name_to_iata_norm, iata_codes)

    routes["Route"] = routes["Route"].astype(str).fillna("")
    origins = []
    destinations = []
    vias = []
    unmatched_all = []

    for route in routes["Route"]:
        o, d, v = split_route(route)
        oi, di, vi, bad = convert_parts_to_iata(o, d, v, GLOBALS)

        origins.append(oi)
        destinations.append(di)
        vias.append(vi)
        unmatched_all.append(" ".join(bad) if bad else None)

    airports_europe["Origin_IATA"] = origins
    airports_europe["Destination_IATA"] = destinations
    airports_europe["Via_IATA"] = vias

    unique_unmatched = pd.Series(unmatched_all).dropna().unique()

    with open(PROCESSED_DATA_DIR / "wynik.txt", "w", encoding="utf-8") as f:
        for item in unique_unmatched:
            f.write(f"{item}\n")

    file_path = PROCESSED_DATA_DIR / "zmapowany.csv"
    airports_europe.to_csv(file_path, index=False, encoding="utf-8")
    logger.info(f"Zapisano do: {file_path}")


if __name__ == "__main__":
    main()
