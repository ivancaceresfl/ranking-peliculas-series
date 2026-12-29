import csv
import io
import json
import sys
from pathlib import Path
from unittest.mock import call, patch

import pytest

SCRIPTS_DIRECTORY = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIRECTORY))

import main
import netflix
import tmdb


TSV_COLUMNS = [
    "country_name",
    "country_iso2",
    "week",
    "category",
    "weekly_rank",
    "show_title",
    "season_title",
    "cumulative_weeks_in_top_10",
]


def make_tsv(rows, columns=TSV_COLUMNS):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=columns, delimiter="\t")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def netflix_row(
    rank,
    title,
    week="2026-12-20",
    country="BO",
    category="Films",
):
    return {
        "country_name": "Bolivia",
        "country_iso2": country,
        "week": week,
        "category": category,
        "weekly_rank": str(rank),
        "show_title": title,
        "season_title": "N/A",
        "cumulative_weeks_in_top_10": "1",
    }


def test_parser_selects_latest_bolivia_films_and_sorts_numeric_rank():
    rows = [
        netflix_row(10, "Tenth"),
        netflix_row(2, "Second"),
        netflix_row(1, "First"),
        netflix_row(1, "Old week", week="2026-12-13"),
        netflix_row(1, "TV show", category="TV"),
        netflix_row(1, "Other country", country="AR"),
    ]

    week, movies = netflix.parse_netflix_tsv(make_tsv(rows))

    assert week == "2026-12-20"
    assert movies == [
        {"posicion": 1, "titulo": "First"},
        {"posicion": 2, "titulo": "Second"},
        {"posicion": 10, "titulo": "Tenth"},
    ]


def test_parser_limits_output_to_top_ten():
    rows = [netflix_row(rank, "Movie {}".format(rank)) for rank in range(12, 0, -1)]

    _, movies = netflix.parse_netflix_tsv(make_tsv(rows))

    assert len(movies) == 10
    assert [movie["posicion"] for movie in movies] == list(range(1, 11))


@pytest.mark.parametrize(
    "tsv, message",
    [
        (
            make_tsv([], columns=TSV_COLUMNS[:-1]),
            "columnas requeridas",
        ),
        (
            make_tsv([netflix_row(1, "Film", country="AR")]),
            "filas Films para BO",
        ),
    ],
)
def test_parser_fails_for_invalid_schema_or_no_bolivia_rows(tsv, message):
    with pytest.raises(netflix.NetflixError, match=message):
        netflix.parse_netflix_tsv(tsv)


def test_parser_fails_on_non_numeric_rank():
    with pytest.raises(netflix.NetflixError, match="puesto no numérico"):
        netflix.parse_netflix_tsv(make_tsv([netflix_row("one", "Film")]))


def test_search_uses_english_and_details_are_requested_in_spanish():
    candidate = {
        "id": 99,
        "title": "Dr Seuss the Grinch",
        "original_title": "Dr. Seuss' The Grinch",
    }
    localized_details = {
        "id": 99,
        "title": "El Grinch",
        "original_title": "Dr. Seuss' The Grinch",
        "overview": "Sinopsis en español",
        "poster_path": "/poster.jpg",
        "release_date": "2018-11-08",
        "vote_average": 6.9,
    }
    with patch(
        "tmdb._request_json",
        side_effect=[
            {"results": [candidate]},
            localized_details,
        ],
    ) as request:
        result = tmdb.find_movie_by_title("Dr. Seuss' The Grinch", "fake-key")

    assert result["tmdb_id"] == 99
    assert result["titulo"] == "El Grinch"
    assert result["sinopsis"] == "Sinopsis en español"
    assert request.call_args_list == [
        call(
            "/search/movie",
            {
                "query": "Dr. Seuss' The Grinch",
                "language": "en-US",
                "page": 1,
            },
            "fake-key",
        ),
        call("/movie/99", {"language": "es-ES"}, "fake-key"),
    ]


def test_multiple_exact_candidates_choose_unique_netflix_bolivia_match():
    candidates = [
        {"id": 1, "title": "Same-title"},
        {"id": 2, "original_title": "Same title!"},
    ]
    details = {
        "id": 2,
        "title": "Título localizado",
        "overview": "Sinopsis",
        "poster_path": None,
        "release_date": "2020-01-01",
        "vote_average": 7,
    }
    with patch(
        "tmdb._request_json",
        side_effect=[
            {"results": candidates},
            {"results": {"BO": {"flatrate": [{"provider_id": 337}]} }},
            {"results": {"BO": {"flatrate": [{"provider_id": 8}]} }},
            details,
        ],
    ) as request:
        result = tmdb.find_movie_by_title("Same title", "fake-key")

    assert result["tmdb_id"] == 2
    assert result["titulo"] == "Título localizado"
    assert request.call_args_list[1] == call(
        "/movie/1/watch/providers", {}, "fake-key"
    )
    assert request.call_args_list[2] == call(
        "/movie/2/watch/providers", {}, "fake-key"
    )
    assert request.call_args_list[3] == call(
        "/movie/2", {"language": "es-ES"}, "fake-key"
    )


def test_search_does_not_choose_when_netflix_availability_is_not_unique():
    with patch(
        "tmdb._request_json",
        side_effect=[
            {"results": [{"id": 1, "title": "Same title"}, {"id": 2, "title": "Same title"}]},
            {"results": {"BO": {"flatrate": [{"provider_id": 8}]}}},
            {"results": {"BO": {"flatrate": [{"provider_id": 8}]}}},
        ],
    ):
        assert tmdb.find_movie_by_title("Same title", "fake-key") is None


def test_manual_correction_fetches_localized_details_without_search():
    details = {
        "id": 360920,
        "title": "El Grinch",
        "overview": "Sinopsis en español",
        "poster_path": "/grinch.jpg",
        "release_date": "2018-11-08",
        "vote_average": 6.9,
    }
    with patch("tmdb._request_json", return_value=details) as request:
        result = tmdb.find_movie_by_title(
            "Dr. Seuss' The Grinch", "fake-key", correction_id=360920
        )

    assert result["tmdb_id"] == 360920
    assert result["titulo"] == "El Grinch"
    request.assert_called_once_with(
        "/movie/360920", {"language": "es-ES"}, "fake-key"
    )


def test_corrections_file_contains_only_user_approved_override():
    assert main.load_corrections() == {"Dr. Seuss' The Grinch": 360920}


def test_main_passes_manual_override_for_grinch_title(tmp_path):
    movie = {
        "tmdb_id": 360920,
        "titulo": "El Grinch",
        "sinopsis": "Sinopsis localizada",
        "poster": "",
        "fecha_estreno": "2018-11-08",
        "puntuacion": 6.9,
    }
    with patch(
        "main.get_netflix_weekly_top10",
        return_value=(
            "2026-12-20",
            [{"posicion": 4, "titulo": "Dr. Seuss' The Grinch"}],
        ),
    ), patch("main.get_weekly_platform_data", return_value=([], [])), patch(
        "main.find_movie_by_title", return_value=movie
    ) as find_movie:
        main.generar_semana("fake-key", tmp_path / "semana.json", ["Netflix"])

    find_movie.assert_called_once_with(
        "Dr. Seuss' The Grinch", "fake-key", 360920
    )


def test_main_merges_sources_and_keeps_unmatched_titles(tmp_path, capsys):
    titles = [
        {"posicion": 1, "titulo": "Matched Film"},
        {"posicion": 2, "titulo": "Unknown Film"},
    ]
    matched = {
        "tmdb_id": 45,
        "sinopsis": "Description",
        "poster": "https://image.tmdb.org/t/p/w500/poster.jpg",
        "fecha_estreno": "2020-01-01",
        "puntuacion": 7.0,
    }
    other_platform = {"id": 337, "nombre": "Disney+", "peliculas": []}
    with (
        patch(
            "main.get_netflix_weekly_top10",
            return_value=("2026-12-20", titles),
        ),
        patch(
            "main.get_weekly_platform_data",
            return_value=([other_platform], []),
        ) as get_platforms,
        patch(
            "main.find_movie_by_title",
            side_effect=[matched, None],
        ) as find_movie,
    ):
        output_path = tmp_path / "semana.json"
        main.generar_semana("fake-key", output_path)

    data = json.loads(output_path.read_text(encoding="utf-8"))
    assert data["plataformas"] == [
        {
            "id": 8,
            "nombre": "Netflix",
            "fuente": "netflix",
            "fecha_semana": "2026-12-20",
            "peliculas": [
                {
                    "posicion": 1,
                    "tmdb_id": 45,
                    "titulo": "Matched Film",
                    "sinopsis": "Description",
                    "poster": "https://image.tmdb.org/t/p/w500/poster.jpg",
                    "fecha_estreno": "2020-01-01",
                    "puntuacion": 7.0,
                },
                {
                    "posicion": 2,
                    "tmdb_id": None,
                    "titulo": "Unknown Film",
                    "sinopsis": "",
                    "poster": "",
                    "fecha_estreno": "",
                    "puntuacion": 0,
                },
            ],
        },
        {
            "id": 337,
            "nombre": "Disney+",
            "peliculas": [],
            "fuente": "tmdb",
        },
    ]
    get_platforms.assert_called_once_with(
        "fake-key",
        ["Amazon Prime Video", "Disney+", "HBO Max", "Paramount+", "Apple TV+"],
        on_missing=main._warn_missing_platform,
    )
    assert find_movie.call_count == 2
    assert "Unknown Film" in capsys.readouterr().err
    assert "fecha_semana" not in data["plataformas"][1]


def test_netflix_download_error_does_not_overwrite_existing_json(tmp_path):
    output_path = tmp_path / "semana.json"
    existing_json = '{"previous": "data"}\n'
    output_path.write_text(existing_json, encoding="utf-8")

    with patch(
        "main.get_netflix_weekly_top10",
        side_effect=netflix.NetflixError("simulated download error"),
    ):
        with pytest.raises(netflix.NetflixError):
            main.generar_semana("fake-key", output_path)

    assert output_path.read_text(encoding="utf-8") == existing_json
    assert list(tmp_path.iterdir()) == [output_path]