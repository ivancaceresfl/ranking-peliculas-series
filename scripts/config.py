import os
from pathlib import Path

from dotenv import load_dotenv


TMDB_API_BASE = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w500"
TMDB_TIMEOUT_SECONDS = 30
COUNTRY_CODE = "BO"
LANGUAGE = "es-ES"
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "web" / "data" / "semana.json"
PROJECT_ROOT = Path(__file__).resolve().parent.parent

PLATFORMS = (
    "Netflix",
    "Amazon Prime Video",
    "Disney+",
    "HBO Max",
    "Paramount+",
    "Apple TV+",
)


def get_api_key():
    load_dotenv(dotenv_path=PROJECT_ROOT / ".env")
    api_key = os.environ.get("TMDB_API_KEY")
    if not api_key:
        raise ValueError("Configura la variable de entorno TMDB_API_KEY.")
    return api_key