"""Configuration loader and validator for PySentinel."""

import json
import os
from typing import Any

REQUIRED_KEYS = (
    "min_free_percent",
    "fail_free_percent",
    "max_folder_mb",
    "max_file_mb",
    "fail_file_mb",
    "folders_to_watch",
    "disk_path",
)


class ConfigError(Exception):
    """Raised when configuration cannot be loaded or is missing required structure."""


def load_config(config_path: str = "config.json") -> dict[str, Any]:
    """Load and validate the PySentinel JSON configuration file."""
    if not os.path.exists(config_path):
        raise ConfigError(f"Configuration file not found: '{config_path}'")

    try:
        with open(config_path, "r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Corrupted JSON in '{config_path}': {exc}") from exc
    except OSError as exc:
        raise ConfigError(f"Unable to read '{config_path}': {exc}") from exc

    if not isinstance(data, dict):
        raise ConfigError(f"Invalid configuration format in '{config_path}': expected a JSON object.")

    missing_keys = [key for key in REQUIRED_KEYS if key not in data]
    if missing_keys:
        raise ConfigError(
            f"Missing required configuration key(s) in '{config_path}': {', '.join(missing_keys)}"
        )

    return data
