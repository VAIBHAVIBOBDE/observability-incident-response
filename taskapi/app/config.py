"""Settings come from environment variables, so one image runs everywhere."""

import os

from sqlalchemy import URL


def database_url():
    if os.getenv("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    # URL.create escapes special characters in generated passwords.
    return URL.create(
        "postgresql+psycopg",
        username=os.getenv("DB_USER", "taskapi"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "taskapi"),
    )


APP_VERSION = os.getenv("APP_VERSION", "dev")
