import os


def _bool_env(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


class Config:
    MONGO_URI = os.environ["MONGO_URI"]
    MONGO_DATABASE = os.environ.get("MONGO_DATABASE", "iep_fund")
    REDIS_HOST = os.environ["REDIS_HOST"]
    REDIS_PORT = int(os.environ.get("REDIS_PORT", 6379))

    JWT_SECRET_KEY = os.environ["JWT_SECRET_KEY"]
    JWT_TOKEN_LOCATION = ["headers"]

    ROLES_FIELD = os.environ.get("ROLES_FIELD", "role")
    DIRECTOR_ROLE = os.environ.get("DIRECTOR_ROLE", "director")

    BLOCKCHAIN_ENABLED = _bool_env("BLOCKCHAIN_ENABLED", False)
    PROVIDER_URL = os.environ.get("PROVIDER_URL")
