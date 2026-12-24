"""OpenAI provider (the workplan's choice): Responses API + embeddings + moderation.

Defaults follow the workplan: gpt-6.2-sol for answers with gpt-6-luna as the
cheaper fallback. Both are reasoning models, so we send `reasoning.effort`
("low" keeps WhatsApp replies quick; Sol rejects "none") and no temperature.
"""

from __future__ import annotations

import json
import logging

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    BadRequestError,
)

from .base import AIError, AnswerDraft, AnswerRequest, Moderation
from .prompts import ANSWER_SCHEMA, SYSTEM_PROMPT, build_user_prompt

log = logging.getLogger("sauti.ai.openai")


class OpenAIProvider:
    name = "openai"
    supports_embeddings = True

    def __init__(self, *, api_key: str, model: str, fallback_model: str | None = None, reasoning_effort: str | None = "low",
                 max_output_tokens: int = 6000, embedding_model: str = "text-embedding-3-small",
                 moderation_model: str = "omni-moderation-latest", timeout: float = 45.0, base_url: str | None = None,
                 client: AsyncOpenAI | None = None) -> None:
        self.client = client or AsyncOpenAI(api_key=api_key, base_url=base_url, timeout=timeout, max_retries=2)
        self.model = model
        self.fallback_model = fallback_model
        self.reasoning_effort = reasoning_effort
        self.max_output_tokens = max_output_tokens
        self.embedding_model = embedding_model
        self.moderation_model = moderation_model

    async def aclose(self) -> None:
        await self.client.close()

    # ---------------------------------------------------------- embeddings

    async def embed(self, texts: list[str]) -> list[list[float]]:
        out: list[list[float]] = []
        try:
            for start in range(0, len(texts), 64):
                resp = await self.client.embeddings.create(model=self.embedding_model, input=texts[start : start + 64])
                out.extend(item.embedding for item in sorted(resp.data, key=lambda d: d.index))
        except (APIConnectionError, APITimeoutError, APIStatusError) as exc:
            raise AIError(f"embeddings failed: {exc}") from exc
        return out

    # ---------------------------------------------------------- moderation

    async def moderate(self, text: str) -> Moderation:
        try:
            resp = await self.client.moderations.create(model=self.moderation_model, input=text)
        except (APIConnectionError, APITimeoutError, APIStatusError) as exc:
            log.warning("moderation unavailable: %s", exc)
            return Moderation()  # fail open: the answer prompt still applies its own rules
        result = resp.results[0]
        cats = result.categories.model_dump(by_alias=True) if hasattr(result.categories, "model_dump") else dict(result.categories)
        return Moderation(flagged=bool(result.flagged), categories=sorted(k for k, v in cats.items() if v))

    # ------------------------------------------------------------- answers

    async def _respond(self, model: str, request: AnswerRequest, *, structured: bool, reasoning: bool) -> AnswerDraft:
        kwargs: dict = {
            "model": model,
            "input": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(request)},
            ],
            "max_output_tokens": self.max_output_tokens,
        }
        if structured:
            kwargs["text"] = {"format": {"type": "json_schema", "name": "dira_answer", "schema": ANSWER_SCHEMA, "strict": True}}
        if reasoning and self.reasoning_effort:
            kwargs["reasoning"] = {"effort": self.reasoning_effort}
        resp = await self.client.responses.create(**kwargs)
        if getattr(resp, "status", "completed") == "incomplete":
            reason = getattr(getattr(resp, "incomplete_details", None), "reason", "unknown")
            raise AIError(f"response incomplete ({reason})")
        text = (resp.output_text or "").strip()
        if not text:
            raise AIError("empty response")
        if structured:
            data = json.loads(text)
            return AnswerDraft(
                on_topic=bool(data.get("on_topic", True)),
                answer=str(data.get("answer", "")).strip(),
                used_passages=[int(n) for n in data.get("used_passages", []) if isinstance(n, int | float)],
                follow_up=str(data.get("follow_up", "") or "").strip(),
                model=model,
            )
        return AnswerDraft(on_topic=True, answer=text, used_passages=[p.number for p in request.passages[:2]], model=model)

    async def answer(self, request: AnswerRequest) -> AnswerDraft:
        models = [self.model] + ([self.fallback_model] if self.fallback_model and self.fallback_model != self.model else [])
        last: Exception | None = None
        for model in models:
            # Most capable call first; degrade gracefully if a parameter is not supported.
            for structured, reasoning in ((True, True), (True, False), (False, False)):
                try:
                    return await self._respond(model, request, structured=structured, reasoning=reasoning)
                except BadRequestError as exc:
                    last = exc
                    log.warning("openai %s rejected request (structured=%s reasoning=%s): %s", model, structured, reasoning, exc)
                    continue
                except (json.JSONDecodeError, AIError) as exc:
                    last = exc
                    log.warning("openai %s gave an unusable answer: %s", model, exc)
                    continue
                except (APIConnectionError, APITimeoutError, APIStatusError) as exc:
                    last = exc
                    log.warning("openai %s unavailable: %s", model, exc)
                    break  # try the fallback model
        raise AIError(f"OpenAI answer failed: {last}")
