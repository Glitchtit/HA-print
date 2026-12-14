"""Lightweight client for the HA-print add-on itself."""
from __future__ import annotations

import logging
from typing import Any

import httpx
from homeassistant.util.ssl import get_default_context

from .errors import raise_for_error

logger = logging.getLogger(__name__)

PRINT_TIMEOUT_S = 20


class PrinterClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    async def health(self) -> dict[str, Any]:
        async with httpx.AsyncClient(verify=get_default_context(), timeout=5) as client:
            r = await client.get(f"{self.base_url}/api/health")
            r.raise_for_status()
            return r.json()

    async def print_shopping_list(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post_print("/api/print/shopping-list", payload)

    async def print_recipe(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post_print("/api/print/recipe", payload)

    async def _post_print(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        async with httpx.AsyncClient(
            verify=get_default_context(), timeout=PRINT_TIMEOUT_S
        ) as client:
            try:
                r = await client.post(f"{self.base_url}{path}", json=payload)
            except httpx.TimeoutException as exc:
                # httpx timeouts have an empty message; say what happened instead.
                raise RuntimeError(
                    f"HA-print add-on did not answer within {PRINT_TIMEOUT_S} s; "
                    "the label may still print"
                ) from exc
            raise_for_error(r)
            return r.json()
