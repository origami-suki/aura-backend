import time
import asyncio
import jwt
from app.config import settings

class JWTManager:
    def __init__(self):
        self._token = None
        self._expires_at = 0
        self._lock = asyncio.Lock()
        with open(settings.qweather_private_key_path, 'r') as f:
            self._private_key = f.read()

    async def get_token(self) -> str:
        async with self._lock:
            if time.time() > self._expires_at - 60:
                self._generate_token()
            return self._token

    def _generate_token(self):
        now = int(time.time())
        payload = {
            'iat': now - 30,
            'exp': now + 900,
            'sub': settings.qweather_sub
        }
        headers = {
            'alg': 'EdDSA',
            'kid': settings.qweather_kid
        }
        self._token = jwt.encode(payload, self._private_key, algorithm='EdDSA', headers=headers)
        self._expires_at = now + 900
