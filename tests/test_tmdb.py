import json
import re
import sys
from datetime import date
from pathlib import Path
from unittest.mock import call, patch

import pytest

SCRIPTS_DIRECTORY = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIRECTORY))

import main
import tmdb
from guardar import guardar_json


def sample_movie(movie_id):
    return {
        "id": movie_id,
        "title": "Película {}".format(movie_id),
        "overview": "Sinopsis de ejemplo",
        "poster_path": "/poster-{}.jpg".format(movie_id),
        "release_date": "2026-01-02",
        "vote_average": 7.5,
    }


def test_discover_uses_bolivia_subscription_filter_and_limits_to_ten():
    with patch(
        "tmdb._request_json",
        return_value={"results": [sample_movie(index) for index in range(1, 13)]},
    ) as request:
        movies = tmdb.get_platform_movies(8, "fake-key")

    assert len(movies) == 10
    assert [movie["posicion"] for movie in movies] == list(range(1, 11))
    assert movies[0]["tmdb_id"] == 1
    assert request.call_args == call(
        "/discover/movie",
        {
            "watch_region": "BO",
            "with_watch_providers": 8,
            "with_watch_monetization_types": "flatrate",
            "sort_by": "popularity.desc",
            "language": "es-ES",
            "page": 1,
        },
        "fake-key",
    )


def test_main_generates_json_with_agreed_schema_and_uses_mocked_api(tmp_path):
    provider_response = {
        "results": [{"provider_id": 8, "provider_name": "Netflix"}]
    }
    discover_response = {"results": [sample_movie(55)]}
    with patch(
        "tmdb._request_json",
        side_effect=[provider_response, discover_response],
    ) as request:
        output_path = tmp_path / "semana.json"
        main.generar_semana("fake-key", output_path, ["Netflix"])

    data = json.loads(output_path.read_text(encoding="utf-8"))
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", data["actualizado"])
    assert data["actualizado"] == date.today().isoformat()
    assert data["pais"] == "BO"
    assert data["plataformas"] == [
        {
            "id": 8,
            "nombre": "Netflix",
            "peliculas": [
                {
                    "posicion": 1,
                    "tmdb_id": 55,
                    "titulo": "Película 55",
                    "sinopsis": "Sinopsis de ejemplo",
                    "poster": "https://image.tmdb.org/t/p/w500/poster-55.jpg",
                    "fecha_estreno": "2026-01-02",
                    "puntuacion": 7.5,
                }
            ],
        }
    ]
    assert request.call_count == 2
    assert request.call_args_list[0].args[1]["watch_region"] == "BO"
    assert request.call_args_list[1].args[1]["watch_region"] == "BO"
    assert (
        request.call_args_list[1].args[1]["with_watch_monetization_types"]
        == "flatrate"
    )


def test_empty_results_write_empty_platform_movie_list(tmp_path):
    with patch(
        "tmdb._request_json",
        side_effect=[
            {"results": [{"provider_id": 8, "provider_name": "Netflix"}]},
            {"results": []},
        ],
    ):
        output_path = tmp_path / "semana.json"
        main.generar_semana("fake-key", output_path, ["Netflix"])

    data = json.loads(output_path.read_text(encoding="utf-8"))
    assert data["plataformas"][0]["peliculas"] == []


def test_incomplete_movie_fields_use_empty_values(tmp_path):
    with patch(
        "tmdb._request_json",
        side_effect=[
            {"results": [{"provider_id": 8, "provider_name": "Netflix"}]},
            {"results": [{"id": 77}]},
        ],
    ):
        output_path = tmp_path / "semana.json"
        main.generar_semana("fake-key", output_path, ["Netflix"])

    movie = json.loads(output_path.read_text(encoding="utf-8"))["plataformas"][0][
        "peliculas"
    ][0]
    assert movie == {
        "posicion": 1,
        "tmdb_id": 77,
        "titulo": "",
        "sinopsis": "",
        "poster": "",
        "fecha_estreno": "",
        "puntuacion": 0,
    }


def test_api_error_does_not_overwrite_existing_json(tmp_path):
    output_path = tmp_path / "semana.json"
    previous_contents = '{"previous": true}\n'
    output_path.write_text(previous_contents, encoding="utf-8")

    with patch("tmdb._request_json", side_effect=tmdb.TMDBError("API error")):
        with pytest.raises(tmdb.TMDBError):
            main.generar_semana("fake-key", output_path, ["Netflix"])

    assert output_path.read_text(encoding="utf-8") == previous_contents
    assert list(tmp_path.iterdir()) == [output_path]


def test_guardar_json_round_trips_utf8_json(tmp_path):
    expected = {"pais": "BO", "titulo": "Película"}
    output_path = tmp_path / "nested" / "semana.json"

    guardar_json(expected, output_path)

    assert json.loads(output_path.read_text(encoding="utf-8")) == expected