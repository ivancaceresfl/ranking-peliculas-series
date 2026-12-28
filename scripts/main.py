import datetime
import sys

from config import COUNTRY_CODE, OUTPUT_PATH, PLATFORMS, get_api_key
from guardar import guardar_json
from tmdb import TMDBError, get_weekly_platform_data


def _warn_missing_platform(platform_name):
    print(
        "Aviso: TMDB no ofrece {} para BO; se continúa con las demás.".format(platform_name),
        file=sys.stderr,
    )


def generar_semana(api_key, output_path=OUTPUT_PATH, platform_names=PLATFORMS):
    platforms, _ = get_weekly_platform_data(
        api_key, platform_names, on_missing=_warn_missing_platform
    )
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
    except (TMDBError, ValueError, OSError) as exc:
        print("Error: {}".format(exc), file=sys.stderr)
        return 1

    print("Ranking semanal guardado en {}.".format(OUTPUT_PATH))
    return 0


if __name__ == "__main__":
    sys.exit(main())