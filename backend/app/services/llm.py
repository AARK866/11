from __future__ import annotations
import json
from app.core.config import settings


class DeepSeekLLM:
    def __init__(self):
        self.client = None

    async def json(self, system: str, user: str) -> dict:
        if settings.mock_mode:
            raise RuntimeError("MOCK_MODE=true: DeepSeek should not be called")
        if not settings.deepseek_api_key:
            raise RuntimeError("DEEPSEEK_API_KEY is required when MOCK_MODE=false")
        if self.client is None:
            from openai import AsyncOpenAI
            self.client = AsyncOpenAI(api_key=settings.deepseek_api_key, base_url=settings.deepseek_base_url)
        response = await self.client.chat.completions.create(
            model=settings.deepseek_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content or "{}"
        return json.loads(content)

    async def text(self, system: str, user: str) -> str:
        if settings.mock_mode:
            raise RuntimeError("MOCK_MODE=true: DeepSeek should not be called")
        if self.client is None:
            from openai import AsyncOpenAI
            self.client = AsyncOpenAI(api_key=settings.deepseek_api_key, base_url=settings.deepseek_base_url)
        response = await self.client.chat.completions.create(
            model=settings.deepseek_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return response.choices[0].message.content or ""

llm = DeepSeekLLM()
