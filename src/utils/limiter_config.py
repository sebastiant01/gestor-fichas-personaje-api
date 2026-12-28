"""Configuración del limitador de tasa (rate limiting) para endpoints sensibles."""

import os
from slowapi import Limiter
from slowapi.util import get_remote_address
from dotenv import load_dotenv

load_dotenv()

REDIS_URL = (
    f"redis://{os.getenv('REDIS_USERNAME', 'default')}:"
    f"{os.getenv('REDIS_PASSWORD')}@"
    f"{os.getenv('REDIST_HOST_NAME')}:{os.getenv('REDIS_PORT')}"
)

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=REDIS_URL,
)
