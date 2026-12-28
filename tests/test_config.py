import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

SCRIPTS_DIRECTORY = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIRECTORY))

import config


def test_api_key_loads_dotenv_from_project_root():
    with patch.dict(os.environ, {"TMDB_API_KEY": "test-key"}):
        with patch("config.load_dotenv") as load_dotenv:
            assert config.get_api_key() == "test-key"

    load_dotenv.assert_called_once_with(
        dotenv_path=Path(config.__file__).resolve().parent.parent / ".env"
    )


def test_missing_api_key_error_does_not_expose_secret():
    with patch.dict(os.environ, {}, clear=True):
        with patch("config.load_dotenv"):
            with pytest.raises(ValueError) as raised:
                config.get_api_key()
    assert "test-key" not in str(raised.value)
