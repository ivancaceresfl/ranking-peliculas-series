import json
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from config import (
    COUNTRY_CODE,
    LANGUAGE,
    TMDB_API_BASE,
    TMDB_IMAGE_BASE,
    TMDB_TIMEOUT_SECONDS,
)

PROVIDER_NAME_ALIASES = {
    "netflix": ("netflix",),
    "amazon prime video": ("amazon prime video",),
    "disney+": ("disney+", "disney plus"),
    "hbo max": ("hbo max", "max"),
    "paramount+": ("paramount+", "paramount plus"),
    "apple tv+": ("apple tv+", "apple tv plus"),
}


class TMDBError(RuntimeError):
    pass


def _request_json(endpoint, params, api_key):
    query = dict(params)
    query["api_key"] = api_key
    request = Request(
        "{}{}?{}".format(TMDB_API_BASE, endpoint, urlencode(query)),
        headers={"Accept": "application/json"},
    )
    try:
        with urlopen(request, timeout=TMDB_TIMEOUT_SECONDS) as response:
            body = response.read()
    except HTTPError as exc:
        raise TMDBError("TMDB respondió con HTTP {}.".format(exc.code)) from None
    except (URLError, TimeoutError, OSError, HTTPException):
        raise TMDBError(
            "No se pudo completar la solicitud a TMDB (timeout o error de red)."
        ) from None

    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise TMDBError("TMDB devolvió una respuesta JSON inválida.") from None
    if not isinstance(payload, dict):
        raise TMDBError("TMDB devolvió una respuesta con formato inesperado.")
    return payload


def get_bolivia_providers(api_key):
    payload = _request_json(
        "/watch/providers/movie",
        {"watch_region": COUNTRY_CODE, "language": LANGUAGE},
        api_key,
    )
    providers = payload.get("results")
    if not isinstance(providers, list):
        raise TMDBError("La respuesta de proveedores de TMDB no contiene una lista válida.")
    return providers


def resolve_platforms(api_key, platform_names):
    available = get_bolivia_providers(api_key)
    by_name = {}
    for provider in available:
        if not isinstance(provider, dict):
            continue
        name = provider.get("provider_name")
        provider_id = provider.get("provider_id")
        if isinstance(name, str) and isinstance(provider_id, int):
            by_name.setdefault(name.casefold(), (provider_id, name))

    found = []
    missing = []
    for requested_name in platform_names:
        aliases = PROVIDER_NAME_ALIASES.get(
            requested_name.casefold(), (requested_name.casefold(),)
        )
        provider = next((by_name[alias] for alias in aliases if alias in by_name), None)
        if provider is None:
            missing.append(requested_name)
        else:
            found.append({"id": provider[0], "nombre": requested_name})
    return found, missing


def _movie_record(movie, position):
    if not isinstance(movie, dict) or not isinstance(movie.get("id"), int):
        raise TMDBError("TMDB devolvió una película con formato inválido.")

    poster_path = movie.get("poster_path")
    poster = (
        "{}{}".format(TMDB_IMAGE_BASE, poster_path)
        if isinstance(poster_path, str) and poster_path
        else ""
    )
    score = movie.get("vote_average")
    if not isinstance(score, (int, float)):
        score = 0

    title = movie.get("title")
    overview = movie.get("overview")
    release_date = movie.get("release_date")
    return {
        "posicion": position,
        "tmdb_id": movie["id"],
        "titulo": title if isinstance(title, str) else "",
        "sinopsis": overview if isinstance(overview, str) else "",
        "poster": poster,
        "fecha_estreno": release_date if isinstance(release_date, str) else "",
        "puntuacion": score,
    }


def get_platform_movies(provider_id, api_key):
    payload = _request_json(
        "/discover/movie",
        {
            "watch_region": COUNTRY_CODE,
            "with_watch_providers": provider_id,
            "with_watch_monetization_types": "flatrate",
            "sort_by": "popularity.desc",
            "language": LANGUAGE,
            "page": 1,
        },
        api_key,
    )
    results = payload.get("results")
    if not isinstance(results, list):
        raise TMDBError("La respuesta de películas de TMDB no contiene una lista válida.")
    return [_movie_record(movie, index) for index, movie in enumerate(results[:10], 1)]


def get_weekly_platform_data(api_key, platform_names, on_missing=None):
    platforms, missing = resolve_platforms(api_key, platform_names)
    if on_missing is not None:
        for platform_name in missing:
            on_missing(platform_name)
    if not platforms:
        raise TMDBError("TMDB no encontró proveedores configurados para Bolivia.")

    for platform in platforms:
        platform["peliculas"] = get_platform_movies(platform["id"], api_key)
    return platforms, missing