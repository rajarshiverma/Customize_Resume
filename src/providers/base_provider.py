"""
Base AI provider interface.

This module defines the abstract base class that all AI providers
(Gemini, Claude, OpenAI) must implement. This ensures consistent
interface regardless of which provider is used.
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
from pydantic import BaseModel


class AIMessage(BaseModel):
    """
    Structured message for AI communication.

    Used for both input (user messages) and output (AI responses).
    """
    role: str = "user"  # "user", "assistant", "system"
    content: str
    metadata: Dict[str, Any] = {}


class AIResponse(BaseModel):
    """
    Standardized response from any AI provider.

    This wraps the provider-specific response in a common format.
    """
    content: str  # Main text response
    model: str  # Model used (e.g., "gemini-2.0-flash-exp")
    provider: str  # Provider name (e.g., "gemini")

    # Token usage
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None

    # Metadata
    finish_reason: Optional[str] = None
    raw_response: Optional[Dict[str, Any]] = None  # Original provider response

    @property
    def cost_estimate(self) -> Optional[float]:
        """
        Estimate cost in USD based on token usage.

        This is approximate and based on current pricing.
        """
        if not self.total_tokens or not self.provider:
            return None

        # Approximate costs per 1M tokens (as of 2024)
        # These should be updated or moved to config
        costs_per_million = {
            "gemini": 0.075,  # Gemini 2.0 Flash
            "claude": 3.0,    # Claude 3.5 Sonnet
            "openai": 2.5,    # GPT-4o
        }

        cost_per_token = costs_per_million.get(self.provider, 0) / 1_000_000
        return self.total_tokens * cost_per_token


class BaseAIProvider(ABC):
    """
    Abstract base class for all AI providers.

    All providers (Gemini, Claude, OpenAI) must implement these methods
    to ensure consistent interface throughout the application.

    This enables:
    - Easy switching between providers
    - Testing with mock providers
    - Fallback to different providers if one fails
    """

    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: int = 120,
        max_retries: int = 3
    ):
        """
        Initialize the AI provider.

        Args:
            api_key: API key for the provider
            model: Model name to use
            timeout: Request timeout in seconds
            max_retries: Maximum retry attempts for failed requests
        """
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        self.provider_name = self.__class__.__name__.replace("Provider", "").lower()

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AIResponse:
        """
        Generate a response from the AI model.

        Args:
            prompt: User prompt/question
            system_prompt: System instructions (optional)
            temperature: Sampling temperature (0-1, higher = more random)
            max_tokens: Maximum tokens in response
            **kwargs: Provider-specific parameters

        Returns:
            AIResponse: Standardized response object

        Raises:
            ProviderError: If API call fails
        """
        pass

    @abstractmethod
    async def generate_with_messages(
        self,
        messages: List[AIMessage],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AIResponse:
        """
        Generate response from a conversation history.

        Used for multi-turn conversations or when you need fine-grained
        control over message roles (system, user, assistant).

        Args:
            messages: List of messages in conversation
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens in response
            **kwargs: Provider-specific parameters

        Returns:
            AIResponse: Standardized response object

        Raises:
            ProviderError: If API call fails
        """
        pass

    @abstractmethod
    async def generate_structured(
        self,
        prompt: str,
        response_model: type[BaseModel],
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> BaseModel:
        """
        Generate a structured response matching a Pydantic model.

        This is useful for extracting structured data like:
        - ParsedRequirements from job description
        - ContentSelection decisions
        - MatchAnalysis results

        Args:
            prompt: User prompt
            response_model: Pydantic model class for response structure
            system_prompt: System instructions (optional)
            **kwargs: Provider-specific parameters

        Returns:
            Instance of response_model with parsed data

        Raises:
            ProviderError: If API call fails
            ValidationError: If response doesn't match model
        """
        pass

    @abstractmethod
    def generate_sync(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AIResponse:
        """
        Synchronous version of generate().

        Useful for CLI tools and simple scripts that don't need async.

        Args:
            prompt: User prompt/question
            system_prompt: System instructions (optional)
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens in response
            **kwargs: Provider-specific parameters

        Returns:
            AIResponse: Standardized response object
        """
        pass

    def validate_api_key(self) -> bool:
        """
        Validate that the API key is set and not empty.

        Returns:
            True if API key is valid, False otherwise
        """
        return bool(self.api_key and len(self.api_key) > 10)

    def get_provider_info(self) -> Dict[str, Any]:
        """
        Get information about this provider.

        Returns:
            Dict with provider name, model, and configuration
        """
        return {
            "provider": self.provider_name,
            "model": self.model,
            "timeout": self.timeout,
            "max_retries": self.max_retries,
            "api_key_set": self.validate_api_key()
        }


class ProviderError(Exception):
    """
    Exception raised for provider-specific errors.

    Attributes:
        provider: Name of the provider that raised the error
        original_error: The original exception from the provider
        retry_count: How many retries were attempted
    """

    def __init__(
        self,
        message: str,
        provider: str,
        original_error: Optional[Exception] = None,
        retry_count: int = 0
    ):
        self.provider = provider
        self.original_error = original_error
        self.retry_count = retry_count
        super().__init__(f"[{provider}] {message}")


class RateLimitError(ProviderError):
    """Exception raised when rate limit is exceeded."""
    pass


class AuthenticationError(ProviderError):
    """Exception raised for authentication/API key issues."""
    pass


class InvalidRequestError(ProviderError):
    """Exception raised for invalid requests (bad parameters, etc.)."""
    pass


# Helper function to create provider instance
def create_provider(
    provider_name: str,
    api_key: str,
    model: Optional[str] = None,
    **kwargs
) -> BaseAIProvider:
    """
    Factory function to create appropriate provider instance.

    Args:
        provider_name: "gemini", "claude", or "openai"
        api_key: API key for the provider
        model: Model name (uses default if not specified)
        **kwargs: Additional provider configuration

    Returns:
        Initialized provider instance

    Raises:
        ValueError: If provider_name is not recognized

    Example:
        >>> provider = create_provider("gemini", api_key="...")
        >>> response = provider.generate_sync("Hello!")
    """
    provider_name = provider_name.lower()

    if provider_name == "gemini":
        from src.providers.gemini_provider import GeminiProvider
        default_model = "gemini-2.0-flash-exp"
        return GeminiProvider(api_key, model or default_model, **kwargs)

    elif provider_name == "claude":
        from src.providers.claude_provider import ClaudeProvider
        default_model = "claude-3-5-sonnet-20241022"
        return ClaudeProvider(api_key, model or default_model, **kwargs)

    elif provider_name == "openai":
        from src.providers.openai_provider import OpenAIProvider
        default_model = "gpt-4o"
        return OpenAIProvider(api_key, model or default_model, **kwargs)

    else:
        raise ValueError(
            f"Unknown provider: {provider_name}. "
            f"Supported providers: gemini, claude, openai"
        )
