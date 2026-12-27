import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env(name: str, default: str = "") -> str:
    return os.getenv(name) or default


ORDER_STEP_SECONDS = int(env("ORDER_STEP_SECONDS", "20"))
CONFIRMATION_TTL_SECONDS = int(env("CONFIRMATION_TTL_SECONDS", "300"))
HIGH_VALUE_LIMIT = 2000
