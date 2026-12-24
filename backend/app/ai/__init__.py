"""AI module: answers, embeddings and moderation behind one interface."""

from __future__ import annotations

from ..config import Settings
from .base import (
    AIError,
    AIProvider,
    AnswerDraft,
    AnswerRequest,
    Moderation,
    SourcePassage,
    Turn,
)
from .local_provider import LocalProvider


def build_provider(settings: Settings) -> AIProvider:
    if settings.ai_provider == "openai":
        from .openai_provider import OpenAIProvider

        return OpenAIProvider(
            api_key=settings.secret("openai_api_key") or "",
            model=settings.openai_model,
            fallback_model=settings.openai_fallback_model,
            reasoning_effort=settings.openai_reasoning_effort,
            max_output_tokens=settings.openai_max_output_tokens,
            embedding_model=settings.openai_embedding_model,
            moderation_model=settings.openai_moderation_model,
            timeout=settings.openai_timeout_seconds,
            base_url=settings.openai_base_url,
        )
    if settings.ai_provider == "http":
        from .http_provider import HTTPProvider

        return HTTPProvider(
            url=settings.ai_module_url or "",
            embed_url=settings.ai_module_embed_url,
            api_key=settings.secret("ai_module_api_key"),
            timeout=settings.ai_module_timeout_seconds,
        )
    return LocalProvider()


__all__ = ["AIError", "AIProvider", "AnswerDraft", "AnswerRequest", "LocalProvider", "Moderation", "SourcePassage", "Turn",
           "build_provider"]
