import logging
from typing import Any, List, Optional

from openai import OpenAI
from openai.types.chat import ChatCompletion, ChatCompletionMessageParam

from backend.settings import OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL


class OpenAIService:
    """
    OpenAI service using the latest OpenAI Python client (v1.0+)
    Implements LLM client interface for nano-agent integration
    """

    _client: Optional[OpenAI] = None

    def __init__(
        self,
        logger: Optional[logging.Logger] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ):
        self.api_key = api_key or str(OPENAI_API_KEY) if OPENAI_API_KEY else None
        self.base_url = base_url or str(OPENAI_BASE_URL) if OPENAI_BASE_URL else None
        self.model = model or str(OPENAI_MODEL) if OPENAI_MODEL else "gpt-3.5-turbo"
        self.client = self._get_client()
        self.logger = logger or logging.getLogger(__name__)

    @classmethod
    def _get_client(cls) -> OpenAI:
        """Get or create OpenAI client singleton"""
        if cls._client is None:
            api_key = str(OPENAI_API_KEY) if OPENAI_API_KEY else None
            base_url = str(OPENAI_BASE_URL) if OPENAI_BASE_URL else None
            cls._client = OpenAI(
                api_key=api_key,
                base_url=base_url,
            )
        return cls._client

    def _create_client(self) -> OpenAI:
        """Create a new OpenAI client with instance-specific settings"""
        api_key = str(self.api_key) if self.api_key else None
        base_url = str(self.base_url) if self.base_url else None
        return OpenAI(
            api_key=api_key,
            base_url=base_url,
        )

    @classmethod
    def factory(cls) -> "OpenAIService":
        """Factory method for default configuration"""
        return cls()

    def generate_response(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        system_message: Optional[str] = None,
    ) -> str:
        """
        Generate response from OpenAI - compatible with ILLMClient protocol

        Args:
            prompt: User prompt to send to the model
            temperature: Sampling temperature (0.0 to 2.0)
            max_tokens: Maximum tokens in response
            system_message: Optional system message for context

        Returns:
            Generated response string

        Raises:
            Exception: If OpenAI API call fails
        """
        messages = []

        if system_message:
            messages.append({"role": "system", "content": system_message})

        messages.append({"role": "user", "content": prompt})

        try:
            response: ChatCompletion = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            if not response.choices:
                raise Exception("No response choices returned from OpenAI")

            content = response.choices[0].message.content
            if content is None:
                raise Exception("Empty response content from OpenAI")

            return content

        except Exception as e:
            self.logger.error(f"OpenAI request failed: {e}")
            raise Exception(f"OpenAI service error: {str(e)}")

    def bulk_generate_responses(
        self,
        prompts: List[str],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        system_message: Optional[str] = None,
    ) -> List[str]:
        """
        Generate responses for multiple prompts

        Args:
            prompts: List of user prompts
            temperature: Sampling temperature
            max_tokens: Maximum tokens per response
            system_message: Optional system message

        Returns:
            List of generated responses
        """
        responses = []

        for prompt in prompts:
            try:
                response = self.generate_response(
                    prompt=prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    system_message=system_message,
                )
                responses.append(response)
            except Exception as e:
                self.logger.error(f"Failed to generate response for prompt: {e}")
                responses.append(f"Error: {str(e)}")

        return responses

    def chat_completion(
        self,
        messages: List[ChatCompletionMessageParam],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> ChatCompletion:
        """
        Direct chat completion interface for advanced usage

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature
            max_tokens: Maximum tokens in response
            **kwargs: Additional OpenAI API parameters

        Returns:
            Raw ChatCompletion response object
        """
        try:
            return self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )
        except Exception as e:
            self.logger.error(f"OpenAI chat completion failed: {e}")
            raise

    # Legacy methods for backward compatibility
    def say_to_chat_gpt(self, prompt: str) -> str:
        """Legacy method - use generate_response instead"""
        return self.generate_response(prompt)

    def bulk_say_to_chat_gpt(self, prompts: List[str]) -> List[str]:
        """Legacy method - use bulk_generate_responses instead"""
        return self.bulk_generate_responses(prompts)
