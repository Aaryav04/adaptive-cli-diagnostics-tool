"""
config_manager.py
-------------------
Handles reading, writing, and updating the tool's persistent JSON config.
The config location itself is adaptive (see system_adapter.py), so this
module just deals with I/O and validation once given a path.
"""

import json
import os

DEFAULTS = {
    "warning_cpu_percent": 70,
    "critical_cpu_percent": 90,
    "warning_mem_percent": 75,
    "critical_mem_percent": 90,
    "warning_disk_percent": 80,
    "critical_disk_percent": 90,
    "network_test_host": "8.8.8.8",
    "network_test_port": 53,
    "log_history": True,
    "color_output": True,
}


def ensure_config(path):
    """Create the config file with defaults if it doesn't exist yet."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        with open(path, "w") as f:
            json.dump(DEFAULTS, f, indent=2)
    return path


def load_config(path):
    ensure_config(path)
    try:
        with open(path, "r") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        data = {}
    # Fill in any missing keys with defaults (handles upgrades/corruption)
    merged = {**DEFAULTS, **data}
    return merged


def save_config(path, config: dict):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(config, f, indent=2)


def set_value(path, key, value):
    config = load_config(path)
    if key not in DEFAULTS:
        raise KeyError(f"Unknown config key: {key}")

    # basic type coercion based on the default's type
    default_type = type(DEFAULTS[key])
    try:
        if default_type is bool:
            value = str(value).strip().lower() in ("1", "true", "yes", "on")
        else:
            value = default_type(value)
    except (ValueError, TypeError):
        raise ValueError(f"Value '{value}' is not valid for key '{key}' (expected {default_type.__name__})")

    config[key] = value
    save_config(path, config)
    return config


def get_value(path, key):
    config = load_config(path)
    if key not in config:
        raise KeyError(f"Unknown config key: {key}")
    return config[key]


def reset_config(path):
    save_config(path, dict(DEFAULTS))
    return DEFAULTS
