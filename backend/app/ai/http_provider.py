"""Generic HTTP provider: plug in your own AI module behind a simple JSON contract.

POST {AI_MODULE_URL}
  {"question": "...", "language": "sw" | "en", "user": {"name": "...", "region": "...", "age_group": "..."},
   "history": [{"question": "...", "answer": "..."}],
   "passages": [{"number": 1, "citation": "Dira 2050, uk. 9", "text": "..."}]}
-> {"on_topic": true, "answer": "...", "used_passages": [1], "follow_up": ""}

Optional POST {AI_MODULE_EMBED_URL} {"texts": [...]} -> {"embeddings": [[...], ...]}
Optional POST {AI_MODULE_URL}/moderate {"text": "..."} -> {"flagged": false, "categories": []}
"""

from __future__ import annotations

import logging

import httpx

from .base import AIError, AnswerDraft, AnswerRequest, Moderation
from .local_provider import LocalProvider

log = logging.getLogger("sauti.ai.http")


class HTTPProvider:
    name = "http"

    def __init__(self, *, url: str, embed_url: str | None = None, api_key: str | None = None, timeout: float = 30.0,
                 client: httpx.AsyncClient | None = None) -> None:
        self.url = url.rstrip("/")
        self.embed_url = embed_url
        self.supports_embeddings = bool(embed_url)
        self.embedding_model = "http-module" if embed_url else None
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self.client = client or httpx.AsyncClient(timeout=timeout, headers=headers)
        self._local = LocalProvider()

    async def aclose(self) -> None:
        await self.client.aclose()

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not self.embed_url:
            raise NotImplementedError("AI_MODULE_EMBED_URL is not set")
        try:
            resp = await self.client.post(self.embed_url, json={"texts": texts})
            resp.raise_for_status()
            return resp.json()["embeddings"]
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise AIError(f"embeddings failed: {exc}") from exc

    async def moderate(self, text: str) -> Moderation:
        try:
            resp = await self.client.post(f"{self.url}/moderate", json={"text": text})
            if resp.status_code == 404:
                return await self._local.moderate(text)
            resp.raise_for_status()
            data = resp.json()
            return Moderation(flagged=bool(data.get("flagged")), categories=list(data.get("categories", [])))
        except (httpx.HTTPError, ValueError):
            return await self._local.moderate(text)

    async def answer(self, request: AnswerRequest) -> AnswerDraft:
        body = {
            "question": request.question,
            "language": request.language,
            "user": {"name": request.user_name, "region": request.region, "age_group": request.age_group},
            "history": [{"question": t.question, "answer": t.answer} for t in request.history],
            "passages": [{"number": p.number, "citation": p.citation, "text": p.text} for p in request.passages],
        }
        try:
            resp = await self.client.post(self.url, json=body)
            resp.raise_for_status()
            data = resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise AIError(f"AI module request failed: {exc}") from exc
        if not str(data.get("answer", "")).strip():
            raise AIError("AI module returned an empty answer")
        return AnswerDraft(
            on_topic=bool(data.get("on_topic", True)),
            answer=str(data["answer"]).strip(),
            used_passages=[int(n) for n in data.get("used_passages", [])],
            follow_up=str(data.get("follow_up", "") or ""),
            model=data.get("model", "http-module"),
        )
