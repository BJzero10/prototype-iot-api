import os
from starlette.config import Config
from zoneinfo import ZoneInfo
import logging

API_DIR = os.path.abspath(os.path.dirname(__file__))

config = Config(os.path.join(API_DIR, ".env"))

IS_DEV = config("IS_DEV", cast=bool, default=False)
SQLALCHEMY_ECHO = config("SQLALCHEMY_ECHO", cast=bool, default=False)

DATABASE_ENGINE_POOL_SIZE = config("DATABASE_ENGINE_POOL_SIZE", cast=int, default=20)
DATABASE_ENGINE_MAX_OVERFLOW = config("DATABASE_ENGINE_MAX_OVERFLOW", cast=int, default=0)

# Deal with DB disconnects
# https://docs.sqlalchemy.org/en/20/core/pooling.html#pool-disconnects
DATABASE_ENGINE_POOL_PING = config("DATABASE_ENGINE_POOL_PING", default=False)

SQLALCHEMY_NO_TIMEZONE = config("SQLALCHEMY_NO_TIMEZONE", cast=bool, default=False)

SQLALCHEMY_DATABASE_URI = config("SQLALCHEMY_DATABASE_URI", default="sqlite:///"+os.path.join(API_DIR, "database.db"))

DEFAULT_STATIC_DIR = os.path.join(
    API_DIR, 'public'
)

WS_USE_NODE = config("WS_USE_NODE", cast=bool, default=False)
WITH_HISTORY_DATA = config("WITH_HISTORY_DATA", cast=bool, default=True)

TIME_ZONE_STR = config("TIME_ZONE", default="America/Lima")
TZ = ZoneInfo(TIME_ZONE_STR)

NODE_API = config("NODE_API", default="http://localhost:3001")

STATIC_DIR = config("STATIC_DIR", default=DEFAULT_STATIC_DIR)

LOG_LEVEL = config("LOG_LEVEL", default=logging.WARNING)