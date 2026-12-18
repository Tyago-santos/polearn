from __future__ import annotations

import asyncio
from typing import Any, Protocol

from app.config import Settings
from app.core.errors import AiServiceError


class AiProvider(Protocol):
    name: str

    async def generate(
        self,
        *,
        task: str,
        system: str,
        prompt: str,
        payload: dict[str, Any],
        json_response: bool,
    ) -> str: ...


class GeminiProvider:
    name = "gemini"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._api_keys = settings.gemini_api_keys

    async def generate(
        self,
        *,
        task: str,
        system: str,
        prompt: str,
        payload: dict[str, Any],
        json_response: bool,
    ) -> str:
        if not self._api_keys:
            raise AiServiceError("GEMINI_API_KEY não configurada no backend.")

        body: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": self._settings.gemini_temperature,
                "maxOutputTokens": self._settings.ai_max_output_tokens,
            },
        }
        if json_response:
            body["generationConfig"]["responseMimeType"] = "application/json"

        url = (
            f"{self._settings.gemini_base_url.rstrip('/')}/v1beta/models/"
            f"{self._settings.gemini_model}:generateContent"
        )

        last_error: Exception | None = None
        async with httpx_client(self._settings.gemini_timeout_seconds) as client:
            for api_key in self._api_keys:
                try:
                    response = await client.post(
                        url, json=body, headers={"x-goog-api-key": api_key}
                    )
                    if response.status_code in {429, 500, 502, 503, 504}:
                        last_error = AiServiceError(
                            "A IA está temporariamente indisponível. Tente novamente em instantes."
                        )
                        continue
                    if response.status_code >= 400:
                        # 400/403 normalmente indicam configuração/chave; tenta a próxima chave
                        last_error = AiServiceError(
                            "Falha ao consultar a API Gemini.",
                            details=response.text[:300],
                        )
                        continue
                    data = response.json()
                    text = _extract_text(data)
                    if text.strip():
                        return text
                    last_error = AiServiceError("A API Gemini retornou uma resposta vazia.")
                except AiServiceError as exc:
                    last_error = exc
                except Exception as exc:  # rede/timeout
                    last_error = AiServiceError(
                        "Não foi possível conectar ao serviço de IA.", details=str(exc)
                    )

        if isinstance(last_error, AiServiceError):
            raise last_error
        raise AiServiceError("Falha ao consultar a API Gemini.")


def _extract_text(data: dict[str, Any]) -> str:
    candidates = data.get("candidates") or []
    if not candidates:
        return ""
    parts = (candidates[0].get("content") or {}).get("parts") or []
    return "".join(str(part.get("text", "")) for part in parts)


class _HttpxClientContext:
    """Pequeno wrapper para permitir monkeypatch de httpx.AsyncClient em testes."""

    def __init__(self, timeout: float) -> None:
        self._timeout = timeout

    async def __aenter__(self):
        import httpx

        self._client = httpx.AsyncClient(timeout=self._timeout)
        return self._client

    async def __aexit__(self, exc_type, exc, tb):
        await self._client.aclose()


def httpx_client(timeout: float):
    return _HttpxClientContext(timeout)


# Evita depender de loop em import time
_ = asyncio
