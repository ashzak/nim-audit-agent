"""LLM provider abstraction for nim-audit-agent."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    def chat(self, system: str, user: str, max_tokens: int = 1024) -> str:
        """Send a chat message and get a response.

        Args:
            system: System prompt
            user: User message
            max_tokens: Maximum tokens in response

        Returns:
            Response text from the LLM
        """
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name for display."""
        ...


class AnthropicProvider(LLMProvider):
    """Anthropic Claude provider."""

    def __init__(self, model: str = "claude-sonnet-4-20250514", api_key: str | None = None):
        self.model = model
        self._client: Any = None
        self._api_key = api_key

    @property
    def name(self) -> str:
        return f"Anthropic ({self.model})"

    @property
    def client(self) -> Any:
        if self._client is None:
            import anthropic
            if self._api_key:
                self._client = anthropic.Anthropic(api_key=self._api_key)
            else:
                self._client = anthropic.Anthropic()
        return self._client

    def chat(self, system: str, user: str, max_tokens: int = 1024) -> str:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return response.content[0].text


class OpenAIProvider(LLMProvider):
    """OpenAI GPT provider."""

    def __init__(self, model: str = "gpt-4o", api_key: str | None = None):
        self.model = model
        self._client: Any = None
        self._api_key = api_key

    @property
    def name(self) -> str:
        return f"OpenAI ({self.model})"

    @property
    def client(self) -> Any:
        if self._client is None:
            import openai
            if self._api_key:
                self._client = openai.OpenAI(api_key=self._api_key)
            else:
                self._client = openai.OpenAI()
        return self._client

    def chat(self, system: str, user: str, max_tokens: int = 1024) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return response.choices[0].message.content


class OllamaProvider(LLMProvider):
    """Ollama local model provider."""

    def __init__(self, model: str = "kimi-k2.5:cloud", host: str = "http://localhost:11434"):
        self.model = model
        self.host = host

    @property
    def name(self) -> str:
        return f"Ollama ({self.model})"

    def chat(self, system: str, user: str, max_tokens: int = 1024) -> str:
        import httpx

        response = httpx.post(
            f"{self.host}/api/chat",
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "stream": False,
                "options": {
                    "num_predict": max_tokens,
                },
            },
            timeout=300.0,  # 5 minutes for large models
        )
        response.raise_for_status()
        return response.json()["message"]["content"]


def get_provider(
    provider: str = "anthropic",
    model: str | None = None,
    api_key: str | None = None,
) -> LLMProvider:
    """Get an LLM provider by name.

    Args:
        provider: Provider name ('anthropic', 'openai', 'ollama')
        model: Model name (provider-specific default if None)
        api_key: API key for cloud providers

    Returns:
        LLMProvider instance
    """
    provider = provider.lower()

    if provider == "anthropic":
        return AnthropicProvider(
            model=model or "claude-sonnet-4-20250514",
            api_key=api_key,
        )
    elif provider == "openai":
        return OpenAIProvider(
            model=model or "gpt-4o",
            api_key=api_key,
        )
    elif provider == "ollama":
        return OllamaProvider(
            model=model or "kimi-k2.5:cloud",
        )
    else:
        raise ValueError(f"Unknown provider: {provider}. Use 'anthropic', 'openai', or 'ollama'")
