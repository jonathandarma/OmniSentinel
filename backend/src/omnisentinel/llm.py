import json
from typing import Any

from openai import AsyncOpenAI

from omnisentinel.config import Settings


class ReasoningClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = AsyncOpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

    async def complete_json(self, *, system: str, prompt: str, fallback: dict[str, Any]) -> dict[str, Any]:
        if self.client is None:
            return fallback

        response = await self.client.responses.create(
            model=self.settings.openai_model,
            input=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            text={"format": {"type": "json_object"}},
        )
        try:
            return json.loads(response.output_text)
        except (json.JSONDecodeError, AttributeError):
            return fallback

