# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from __future__ import annotations

import json
import os
from pathlib import Path
import urllib.error
import urllib.request


class ShortenerError(Exception):
    """Fallo al obtener el token o al acortar el enlace."""


def get_token(token_path: Path | None = None) -> str:
    """Lee el token de Bitly desde BITLY_TOKEN_PATH (o la ruta dada).

    Falla cerrado: sin token no hay acortamiento.
    """
    path = token_path or Path(
        os.environ.get("BITLY_TOKEN_PATH", str(Path.home() / ".hormigas-avatar" / "bitly.token"))
    )
    if not path.exists() or path.stat().st_size == 0:
        raise ShortenerError(f"Falta el token de Bitly en {path}")
    token = path.read_text(encoding="utf-8").strip()
    if not token:
        raise ShortenerError(f"El token de Bitly en {path} esta vacio")
    return token


class BitlyClient:
    """Cliente mínimo para la API v4 de Bitly."""

    API_URL = "https://api-ssl.bitly.com/v4/shorten"

    def __init__(self, token: str, request_fn=None):
        if not token or not token.strip():
            raise ShortenerError("Token vacio")
        self.token = token.strip()
        self._request_fn = request_fn or self._real_request

    def shorten(self, long_url: str, custom_back_half: str | None = None) -> dict:
        if not long_url or not long_url.startswith(("http://", "https://")):
            raise ShortenerError("URL invalida: debe empezar con http:// o https://")

        payload: dict = {"long_url": long_url}
        if custom_back_half:
            payload["custom_bitlinks"] = [custom_back_half]

        try:
            result = self._request_fn(self.API_URL, self.token, payload)
        except ShortenerError:
            raise
        except Exception as exc:
            raise ShortenerError(f"Fallo al invocar acortador: {exc}") from exc

        if not isinstance(result, dict) or not result.get("link"):
            raise ShortenerError("Respuesta de Bitly sin 'link'")

        return {
            "long_url": long_url,
            "short_url": result["link"],
            "id": result.get("id", result["link"]),
        }

    def _real_request(self, url: str, token: str, payload: dict) -> dict:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw = resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            raise ShortenerError(f"HTTP {exc.code} desde Bitly") from exc
        except urllib.error.URLError as exc:
            raise ShortenerError(f"Error de red al contactar Bitly: {exc.reason}") from exc
        except TimeoutError as exc:
            raise ShortenerError("Timeout al contactar Bitly") from exc
        except OSError as exc:
            raise ShortenerError(f"Error de E/S al contactar Bitly: {exc}") from exc

        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ShortenerError("Respuesta de Bitly no es JSON valido") from exc

        if not isinstance(parsed, dict):
            raise ShortenerError("Respuesta JSON de Bitly inesperada")
        return parsed
