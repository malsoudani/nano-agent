import logging

from openai import OpenAI

from backend.settings import OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL


class OpenAIService:
    _client: OpenAI | None = None

    def __init__(
        self,
        logger: logging.Logger | None = None,
    ):
        self.client = self._get_client()
        self.logger = logger or logging.getLogger(__name__)

    @classmethod
    def _get_client(cls) -> OpenAI:
        if cls._client is None:
            cls._client = OpenAI(
                api_key=OPENAI_API_KEY,
                base_url=OPENAI_BASE_URL,
            )

        return cls._client

    @classmethod
    def factory(cls) -> "OpenAIService":
        return cls()

    def bulk_say_to_chat_gpt(self, prompts: list[str]) -> list[str]:
        messages: list = [{"role": "user", "content": prompt} for prompt in prompts]

        try:
            response = self.client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=messages,
                temperature=0,
            )
        except Exception as e:
            self.logger.error(f"OpenAI request failed: {e}")
            return []
        else:
            return [choice.message.content for choice in response.choices]

    def say_to_chat_gpt(self, prompt: str) -> str:
        return self.bulk_say_to_chat_gpt(prompts=[prompt])[0]
