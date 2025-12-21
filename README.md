# TASS-projekt2-Jasinski-Jarczewski-Rogaczewski

Repozytorium przeznaczone na realizację projektu nr 2 z przedmiotu [TASS]
Techniki analizy sieci społecznych w semestrze 25Z.

Skład zespołu:

- Marcin Jarczewski
- Aleksander Rogaczewski
- Bartosz Jasiński

<a target="_blank" href="https://cookiecutter-data-science.drivendata.org/">
    <img src="https://img.shields.io/badge/CCDS-Project%20template-328F97?logo=cookiecutter" />
</a>

## Uruchomienie projektu

Wymagane:

- `uv`
- `make`

Pobranie zależności:

```bash
make requirements
```

Pobranie danych:

```bash
uv run download-data
```

## Proces przygotowania (łączenia) danych

1. Konwersja pliku `az.xlsx` do formatu CSV

```bash
uv run tass/modeling/convert_xlsx_to_csv.py
```

2. Konwersja pliku `airports.dat` do formatu CSV

```bash
uv run tass/modeling/airports/datconvert.py
```

3. Mapowanie nazw miast i kodów IATA

```bash
uv run tass/modeling/mapowanie.py
```

## Proces wizualizacji danych

1. Uruchomienie skryptu wizualizacji danych

```bash
uv run tass/visuzalization/get_statistics.py
```

## Formatowanie kodu

```bash
make format
```

## Lintowanie kodu

```bash
make lint
```
