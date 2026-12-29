import datetime
import json
import sys
from pathlib import Path

from config import COUNTRY_CODE, OUTPUT_PATH, PLATFORMS, get_api_key
from guardar import guardar_json
from netflix import NetflixError, get_netflix_weekly_top10
from tmdb import TMDBError, find_movie_by_title, get_weekly_platform_data

CORRECTIONS_PATH = Path(__file__).resolve().with_name("correcciones.json")


def _warn_missing_platform(platform_name):
    print(
        "Aviso: TMDB no ofrece {} para BO; se continúa con las demás.".format(platform_name),
        file=sys.stderr,
    )


def _warn_unmatched_netflix_title(title):
    print(
        "Aviso: no se encontró una coincidencia clara en TMDB para Netflix: {}.".format(
            title
        ),
        file=sys.stderr,
    )


def load_corrections(path=CORRECTIONS_PATH):
    try:
        with Path(path).open(encoding="utf-8") as corrections_file:
            corrections = json.load(corrections_file)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError:
        raise ValueError("scripts/correcciones.json no contiene JSON válido.") from None

    if not isinstance(corrections, dict) or any(
        not isinstance(title, str)
        or not title.strip()
        or type(movie_id) is not int
        or movie_id <= 0
        for title, movie_id in corrections.items()
    ):
        raise ValueError(
            "scripts/correcciones.json debe asignar títulos a IDs TMDB enteros positivos."
        )
    return corrections


def generar_semana(api_key, output_path=OUTPUT_PATH, platform_names=PLATFORMS):
    netflix_week, netflix_titles = get_netflix_weekly_top10()
    tmdb_platform_names = [
        name for name in platform_names if name.casefold() != "netflix"
    ]
    tmdb_platforms, _ = get_weekly_platform_data(
        api_key, tmdb_platform_names, on_missing=_warn_missing_platform
    )
    corrections = load_corrections()
    netflix_movies = []
    for item in netflix_titles:
        match = find_movie_by_title(
            item["titulo"], api_key, corrections.get(item["titulo"])
        )
        if match is None:
            _warn_unmatched_netflix_title(item["titulo"])
            match = {
                "tmdb_id": None,
                "sinopsis": "",
                "poster": "",
                "fecha_estreno": "",
                "puntuacion": 0,
            }
        netflix_movies.append(
            {
                "posicion": item["posicion"],
                "tmdb_id": match["tmdb_id"],
                "titulo": match.get("titulo") or item["titulo"],
                "sinopsis": match["sinopsis"],
                "poster": match["poster"],
                "fecha_estreno": match["fecha_estreno"],
                "puntuacion": match["puntuacion"],
            }
        )

    platforms = [
        {
            "id": 8,
            "nombre": "Netflix",
            "fuente": "netflix",
            "fecha_semana": netflix_week,
            "peliculas": netflix_movies,
        }
    ]
    for platform in tmdb_platforms:
        platform["fuente"] = "tmdb"
    platforms.extend(tmdb_platforms)

    data = {
        "actualizado": datetime.date.today().isoformat(),
        "pais": COUNTRY_CODE,
        "plataformas": platforms,
    }
    guardar_json(data, output_path)


def main():
    try:
        api_key = get_api_key()
        generar_semana(api_key)
    except (NetflixError, TMDBError, ValueError, OSError) as exc:
        print("Error: {}".format(exc), file=sys.stderr)
        return 1

    print("Ranking semanal guardado en {}.".format(OUTPUT_PATH))
    return 0


if __name__ == "__main__":
    sys.exit(main())