from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

DEFAULT_STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
PACKAGE_DATA_DIR = Path(__file__).resolve().parents[1] / "data"
load_dotenv(Path(__file__).resolve().parents[1] / ".env")


@dataclass(frozen=True)
class Settings:
    stac_url: str
    viirs_collection: str | None
    data_dir: Path

    @classmethod
    def from_environment(cls) -> Settings:
        configured_data_dir = os.getenv("REMOTE_SENSING_DATA_DIR")
        return cls(
            stac_url=os.getenv("REMOTE_SENSING_STAC_URL", DEFAULT_STAC_URL).rstrip("/"),
            viirs_collection=os.getenv("REMOTE_SENSING_VIIRS_COLLECTION") or None,
            data_dir=(
                Path(configured_data_dir).expanduser() if configured_data_dir else PACKAGE_DATA_DIR
            ),
        )


settings = Settings.from_environment()
