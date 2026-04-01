from openai import OpenAI
from typing import List, Optional, Dict, Any
from config import settings


class LLMService:
    def __init__(
        self,
        provider: str = None,
        model: str = None,
        api_key: str = None,
        base_url: str = None
    ):
        self.provider = provider or settings.LLM_PROVIDER
        self.model = model or settings.LLM_MODEL
        self.api_key = api_key or settings.LLM_API_KEY
        self.base_url = base_url or settings.LLM_BASE_URL

        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )

    def chat(
        self,
        messages: List[Dict[str, str]],
        system: str = "",
        tools: Optional[List[Dict]] = None
    ) -> str:
        full_messages = []
        if system:
            full_messages.append({"role": "system", "content": system})
        full_messages.extend(messages)

        params = {
            "model": self.model,
            "messages": full_messages
        }
        if tools:
            params["tools"] = tools

        response = self.client.chat.completions.create(**params)
        return response.choices[0].message.content

    async def chat_async(
        self,
        messages: List[Dict[str, str]],
        system: str = "",
        tools: Optional[List[Dict]] = None
    ) -> str:
        import asyncio
        return await asyncio.to_thread(self.chat, messages, system, tools)

    def embed(self, text: str) -> List[float]:
        response = self.client.embeddings.create(
            model="text-embedding-3-small",
            input=text
        )
        return response.data[0].embedding

    async def embed_async(self, text: str) -> List[float]:
        import asyncio
        return await asyncio.to_thread(self.embed, text)


llm_service = LLMService()
