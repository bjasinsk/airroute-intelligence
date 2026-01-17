# TASS-projekt2-Jasinski-Jarczewski-Rogaczewski

<details>

<summary>Spis treści</summary>

<!-- TOC -->
* [TASS-projekt2-Jasinski-Jarczewski-Rogaczewski](#tass-projekt2-jasinski-jarczewski-rogaczewski)
  * [Temat projektu](#temat-projektu)
  * [Opis projektu](#opis-projektu)
  * [Struktura projektu](#struktura-projektu)
  * [Uruchomienie projektu](#uruchomienie-projektu)
    * [Opcja 1: Docker (Rekomendowane)](#opcja-1-docker-rekomendowane-dla-szybkiego-startu)
    * [Opcja 2: Lokalne uruchomienie (Development)](#opcja-2-lokalne-uruchomienie-development)
    * [Załadowanie danych do bazy Neo4j](#załadowanie-danych-do-bazy-neo4j)
    * [Proces przygotowania (łączenia) danych](#proces-przygotowania-łączenia-danych)
    * [Proces wizualizacji danych](#proces-wizualizacji-danych)
  * [Praca nad kodem](#praca-nad-kodem)
    * [Formatowanie kodu](#formatowanie-kodu)
    * [Lintowanie kodu](#lintowanie-kodu)
    * [Testowanie kodu](#testowanie-kodu)
    * [Dodawanie zależności](#dodawanie-zależności)
    * [Usuwanie zależności](#usuwanie-zależności)
    * [Pobieranie zależności](#pobieranie-zależności)
    * [Aktualizacja "lockfile"](#aktualizacja-lockfile)
<!-- TOC -->
</details>

<a target="_blank" href="https://cookiecutter-data-science.drivendata.org/">
    <img src="https://img.shields.io/badge/CCDS-Project%20template-328F97?logo=cookiecutter" />
</a>

## Temat projektu

> **Wyszukiwarka potaczen lotniczych w Europie wykorzystujaca opinie o liniach
> lotniczych i lotniskach przesiadkowych.**

## Opis projektu

Repozytorium przeznaczone na realizację projektu nr 2 z przedmiotu [TASS]
Techniki analizy sieci społecznych w semestrze 25Z.

Skład zespołu:

- Marcin Jarczewski
- Aleksander Rogaczewski
- Bartosz Jasiński

## Struktura projektu

```bash
├── data
│   ├── interim
│   ├── processed - dane przetworzone
│   └── raw - dane surowe
├── docker-compose.yml
├── Dockerfile
├── docs
│   └── database_description.md
├── LICENSE
├── Makefile
├── pyproject.toml
├── README.md
├── reports
│   ├── figures
│   └── zbiorcze_statystyki_loty_lotniska.csv
├── scripts
│   └── download_data.py
├── tass
│   ├── app
│   ├── config.py
│   ├── database - kod do obsługi bazy danych i skrypty pomocnicze
│   ├── dataset.py
│   ├── domain - modele domenowe (Airport, Route, Review, Airline)
│   ├── modeling - modelowanie danych (przygotowanie, złączenia, modelowanie)
│   └── visuzalization - wizualizacja danych (statystyki, mapy, wykresy, raporty)
├── tests
│   └── test_backend.py
└── uv.lock
```

## Uruchomienie projektu

> Dostępne komendy można uruchomić za pomocą polecenia `make help`:

```bash
Available rules:

requirements             Install Python dependencies
clean                    Delete all compiled Python files
clean-zip                Delete all zip files
lint                     Lint using ruff (use `make format` to do formatting)
format                   Format source code with ruff
setup-env                Copy .env.example to .env if .env does not exist
create_environment       Set up Python interpreter environment
```

Wymagane:

- `uv`
- `make`

Pobranie zależności:

```bash
make requirements
```

Ustawienie zmiennych środowiskowych:

```bash
make setup-env
```

Pobranie danych:

```bash
uv run download-data
```

Uruchomienie aplikacji:

### Opcja 1: Docker (Rekomendowane dla szybkiego startu)

Najszybszy sposób uruchomienia aplikacji z wszystkimi zależnościami:

```bash
# Konfiguracja
cp .env.example .env

# Uruchomienie (automatyczne budowanie + uruchomienie wszystkich serwisów)
make docker-quickstart
```

Po uruchomieniu:
- **Frontend**: http://localhost:8501
- **Backend API**: http://localhost:8000/docs

📚 **Szczegółowa dokumentacja Docker**: Zobacz [DOCKER.md](DOCKER.md) dla pełnej instrukcji deployment, konfiguracji produkcyjnej, troubleshooting i zaawansowanego użycia.

### Opcja 2: Lokalne uruchomienie (Development)

Aby uruchomić aplikacje lokalnie z poziomu głównego katalogu projektu:

1. Uruchomić backend:
```bash
make start-backend
```

2. Uruchomić frontend:
```bash
make start-frontend
```

### Załadowanie danych do bazy Neo4j

Aby załadować przetworzone dane (lotniska, linie lotnicze, trasy, oceny) do bazy Neo4j, należy uruchomić skrypt:

```bash
uv run tass/database/setup_db.py
```

Upewnij się, że zmienne środowiskowe `NEO4J_*` są poprawnie ustawione w pliku `.env`.

### Proces przygotowania (łączenia) danych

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

### Proces wizualizacji danych

1. Uruchomienie skryptu wizualizacji danych

```bash
uv run tass/visuzalization/get_statistics.py
```

## Praca nad kodem

### Formatowanie kodu

```bash
make format
```

### Lintowanie kodu

```bash
make lint
```

### Testowanie kodu

```bash
make test
```

### Dodawanie zależności

```bash
uv add <package-name>
```

### Usuwanie zależności

```bash
uv remove <package-name>
```

### Pobieranie zależności

```bash
uv sync --frozen
```

### Aktualizacja "lockfile"

```bash
uv lock
```
