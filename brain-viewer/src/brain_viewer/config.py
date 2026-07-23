import argparse
import os
from pathlib import Path

import yaml # type: ignore
from pydantic import BaseModel, ValidationError


class AppSettings(BaseModel):
    brain_dir: str = "/home/dberns/Projects/github/DanielBerns/my-brain"
    port: int = 8000
    host: str = "127.0.0.1"


class DatabaseSettings(BaseModel):
    url: str = "sqlite:///./brain.db"


class LoggingSettings(BaseModel):
    level: str = "INFO"


class AppConfig(BaseModel):
    app: AppSettings
    database: DatabaseSettings
    logging: LoggingSettings


class Config:
    """Central configuration object providing access to specific values."""

    def __init__(self, settings: AppConfig):
        self._settings = settings

    def get_brain_dir(self) -> Path:
        return Path(self._settings.app.brain_dir)

    def get_db_url(self) -> str:
        return self._settings.database.url

    def get_log_level(self) -> str:
        return self._settings.logging.level

    def get_host(self) -> str:
        return self._settings.app.host

    def get_port(self) -> int:
        return self._settings.app.port


def resolve_config_path() -> tuple[Path, bool]:
    """Resolve the path to the config file via CLI, Environment Variable, or default, and check for the --create flag."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", help="Path to the YAML configuration file")
    parser.add_argument(
        "--create",
        action="store_true",
        help="Create a default configuration file if it doesn't exist",
    )
    args, _ = parser.parse_known_args()

    config_path_str = "config.yaml"
    if args.config:
        config_path_str = args.config
    elif "CONFIG_FILE" in os.environ:
        config_path_str = os.environ["CONFIG_FILE"]

    return Path(config_path_str), args.create


def read_config() -> Config:
    """Reads, parses, and validates the YAML configuration file. Generates a default file if missing and --create is provided."""
    config_path, should_create = resolve_config_path()

    if not config_path.exists():
        if should_create:
            print(f"Configuration file not found. Generating default at: {config_path}")
            default_settings = AppConfig(
                app=AppSettings(),
                database=DatabaseSettings(),
                logging=LoggingSettings(),
            )
            config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(config_path, "w") as f:
                yaml.dump(default_settings.model_dump(), f, default_flow_style=False)
        else:
            raise FileNotFoundError(
                f"Configuration file not found at {config_path}. Use --create to generate a default."
            )

    with open(config_path, "r") as f:
        yaml_data = yaml.safe_load(f) or {}

    try:
        settings = AppConfig(**yaml_data)
        return Config(settings)
    except ValidationError as e:
        print(f"Configuration validation error: {e}")
        raise


# A global config object to be imported by other modules.
# For simplicity, we initialize it when the module loads, but it requires config.yaml to exist
# or the app to be called with --create. If the file is missing and no --create is passed, it will raise FileNotFoundError.
# Since FastAPI apps are often run with uvicorn without extra args, we might need to handle the default.
try:
    config = read_config()
except FileNotFoundError:
    # Fallback default for uvicorn runs without --create
    print(
        "Warning: Configuration file not found. Using hardcoded defaults. Run with --create to generate config.yaml."
    )
    default_settings = AppConfig(
        app=AppSettings(), database=DatabaseSettings(), logging=LoggingSettings()
    )
    config = Config(default_settings)
