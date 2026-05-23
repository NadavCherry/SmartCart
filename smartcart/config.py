from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"
INSTANCE_DIR.mkdir(exist_ok=True)

PROFILES_DIR = BASE_DIR / "playwright_profiles"
PROFILES_DIR.mkdir(exist_ok=True)


class Config:
    SECRET_KEY = os.environ.get("SMARTCART_SECRET", "dev-secret-change-me")
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{INSTANCE_DIR / 'smartcart.db'}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_AS_ASCII = False
    PROFILES_DIR = str(PROFILES_DIR)
