import csv
import io
from datetime import date
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


NETFLIX_TOP10_URL = "https://www.netflix.com/tudum/top10/data/all-weeks-countries.tsv"
NETFLIX_TIMEOUT_SECONDS = 30
REQUIRED_COLUMNS = {
    "country_name",
    "country_iso2",
    "week",
    "category",
    "weekly_rank",
    "show_title",
    "season_title",
    "cumulative_weeks_in_top_10",
}


class NetflixError(RuntimeError):
    pass


def _download_tsv():
    request = Request(NETFLIX_TOP10_URL, headers={"Accept": "text/tab-separated-values"})
    try:
        with urlopen(request, timeout=NETFLIX_TIMEOUT_SECONDS) as response:
            return response.read().decode("utf-8-sig")
    except HTTPError as exc:
        raise NetflixError(
            "La descarga del ranking oficial de Netflix falló (HTTP {}).".format(
                exc.code
            )
        ) from None
    except (URLError, TimeoutError, OSError, HTTPException, UnicodeDecodeError):
        raise NetflixError(
            "No se pudo descargar o decodificar el ranking oficial de Netflix."
        ) from None


def parse_netflix_tsv(tsv_text):
    reader = csv.DictReader(io.StringIO(tsv_text), delimiter="\t")
    if reader.fieldnames is None or not REQUIRED_COLUMNS.issubset(reader.fieldnames):
        raise NetflixError(
            "El TSV de Netflix no contiene todas las columnas requeridas."
        )

    bolivia_films = [
        row
        for row in reader
        if (row.get("country_iso2") or "").strip().upper() == "BO"
        and (row.get("category") or "").strip() == "Films"
    ]
    if not bolivia_films:
        raise NetflixError("El TSV oficial de Netflix no contiene filas Films para BO.")

    try:
        latest_week = max(
            date.fromisoformat((row.get("week") or "").strip())
            for row in bolivia_films
        )
    except (KeyError, TypeError, ValueError):
        raise NetflixError("El TSV de Netflix contiene una fecha de semana inválida.") from None

    latest_rows = [
        row
        for row in bolivia_films
        if date.fromisoformat((row.get("week") or "").strip()) == latest_week
    ]
    try:
        ranked_rows = sorted(
            latest_rows, key=lambda row: int((row.get("weekly_rank") or "").strip())
        )
    except (KeyError, TypeError, ValueError):
        raise NetflixError("El TSV de Netflix contiene un puesto no numérico.") from None

    if any(not (row.get("show_title") or "").strip() for row in ranked_rows[:10]):
        raise NetflixError("El TSV de Netflix contiene un título vacío en el Top 10.")

    return latest_week.isoformat(), [
        {
            "posicion": int((row.get("weekly_rank") or "").strip()),
            "titulo": (row.get("show_title") or "").strip(),
        }
        for row in ranked_rows[:10]
    ]


def get_netflix_weekly_top10():
    return parse_netflix_tsv(_download_tsv())