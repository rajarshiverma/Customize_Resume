"""
Google Gemini AI provider implementation.

This module implements the BaseAIProvider interface for Google's Gemini API.
Supports both async and sync operations, structured outputs, and conversation history.
"""

import asyncio
import json
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, ValidationError
from google import genai
# Note: google-genai handles safety settings differently

from src.providers.base_provider import (
    BaseAIProvider,
    AIMessage,
    AIResponse,
    ProviderError,
    RateLimitError,
    AuthenticationError,
    InvalidRequestError
)
from src.utils.logging import get_logger

logger = get_logger(__name__)


class GeminiProvider(BaseAIProvider):
    """
    Google Gemini provider implementation.

    Uses the google-genai SDK to interact with Gemini models.
    Supports: gemini-2.0-flash-exp, gemini-1.5-pro, etc.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.0-flash-exp",
        timeout: int = 120,
        max_retries: int = 3
    ):
        """
        Initialize Gemini provider.

        Args:
            api_key: Google AI API key
            model: Gemini model name
            timeout: Request timeout in seconds
            max_retries: Maximum retry attempts
        """
        super().__init__(api_key, model, timeout, max_retries)

        # Configure the Gemini SDK
        genai.configure(api_key=api_key)

        # Create model instance
        self.client = genai.GenerativeModel(model)

        # Safety settings (permissive for professional content)
        self.safety_settings = {
            HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
        }

        logger.info(f"Initialized Gemini provider with model: {model}")

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AIResponse:
        """
        Generate a response from Gemini.

        Args:
            prompt: User prompt
            system_prompt: System instructions (prepended to prompt)
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum output tokens
            **kwargs: Additional Gemini parameters

        Returns:
            AIResponse with generated content
        """
        # Combine system prompt and user prompt
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"

        # Generation config
        generation_config = GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
            **kwargs
        )

        # Retry logic
        last_error = None
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"Gemini API call attempt {attempt + 1}/{self.max_retries}")

                # Make API call
                response = await self.client.generate_content_async(
                    full_prompt,
                    generation_config=generation_config,
                    safety_settings=self.safety_settings
                )

                # Extract text
                if not response.text:
                    raise ProviderError(
                        "Empty response from Gemini",
                        provider="gemini"
                    )

                # Count tokens (approximate if not available)
                prompt_tokens = response.usage_metadata.prompt_token_count if hasattr(response, 'usage_metadata') else len(full_prompt.split())
                completion_tokens = response.usage_metadata.candidates_token_count if hasattr(response, 'usage_metadata') else len(response.text.split())
                total_tokens = prompt_tokens + completion_tokens

                logger.info(f"Gemini response: {total_tokens} tokens, ${self._estimate_cost(total_tokens):.4f}")

                return AIResponse(
                    content=response.text,
                    model=self.model,
                    provider="gemini",
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=total_tokens,
                    finish_reason=response.candidates[0].finish_reason.name if response.candidates else None,
                    raw_response={"response": str(response)}
                )

            except Exception as e:
                last_error = e
                error_str = str(e).lower()

                # Identify error type
                if "api key" in error_str or "authentication" in error_str:
                    raise AuthenticationError(
                        "Invalid Gemini API key",
                        provider="gemini",
                        original_error=e
                    )
                elif "rate limit" in error_str or "quota" in error_str:
                    logger.warning(f"Rate limit hit, attempt {attempt + 1}/{self.max_retries}")
                    if attempt < self.max_retries - 1:
                        await asyncio.sleep(2 ** attempt)  # Exponential backoff
                        continue
                    raise RateLimitError(
                        "Gemini rate limit exceeded",
                        provider="gemini",
                        original_error=e,
                        retry_count=attempt + 1
                    )
                elif "invalid" in error_str or "bad request" in error_str:
                    raise InvalidRequestError(
                        f"Invalid request: {e}",
                        provider="gemini",
                        original_error=e
                    )
                else:
                    logger.error(f"Gemini error: {e}")
                    if attempt < self.max_retries - 1:
                        await asyncio.sleep(1)
                        continue

        # All retries exhausted
        raise ProviderError(
            f"Failed after {self.max_retries} attempts",
            provider="gemini",
            original_error=last_error,
            retry_count=self.max_retries
        )

    async def generate_with_messages(
        self,
        messages: List[AIMessage],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AIResponse:
        """
        Generate response from conversation history.

        Gemini doesn't have a native chat format like Claude/OpenAI,
        so we convert messages to a formatted prompt.

        Args:
            messages: List of conversation messages
            temperature: Sampling temperature
            max_tokens: Maximum output tokens
            **kwargs: Additional parameters

        Returns:
            AIResponse with generated content
        """
        # Extract system message if present
        system_prompt = None
        conversation_messages = []

        for msg in messages:
            if msg.role == "system":
                system_prompt = msg.content
            else:
                conversation_messages.append(msg)

        # Format conversation as text
        formatted_prompt = "\n\n".join([
            f"{'User' if msg.role == 'user' else 'Assistant'}: {msg.content}"
            for msg in conversation_messages
        ])

        # Generate using standard method
        return await self.generate(
            prompt=formatted_prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )

    async def generate_structured(
        self,
        prompt: str,
        response_model: type[BaseModel],
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> BaseModel:
        """
        Generate structured output matching a Pydantic model.

        Uses JSON mode with schema enforcement.

        Args:
            prompt: User prompt
            response_model: Pydantic model for response
            system_prompt: System instructions
            **kwargs: Additional parameters

        Returns:
            Validated instance of response_model
        """
        # Get JSON schema from Pydantic model
        schema = response_model.model_json_schema()
        schema_str = json.dumps(schema, indent=2)

        # Enhanced system prompt with schema
        structured_system_prompt = f"""You are a JSON API. Respond ONLY with valid JSON matching this schema:

{schema_str}

IMPORTANT:
- Return ONLY the JSON object, no additional text
- Ensure all required fields are present
- Follow the exact schema structure
"""

        if system_prompt:
            structured_system_prompt = f"{system_prompt}\n\n{structured_system_prompt}"

        # Generate with JSON instruction
        response = await self.generate(
            prompt=f"{prompt}\n\nRespond with valid JSON only.",
            system_prompt=structured_system_prompt,
            temperature=0.3,  # Lower temperature for structured output
            **kwargs
        )

        # Parse and validate JSON
        try:
            # Extract JSON from response (handle markdown code blocks)
            content = response.content.strip()

            # Remove markdown code blocks if present
            if content.startswith("```"):
                # Find content between ``` markers
                lines = content.split("\n")
                json_lines = []
                in_code_block = False

                for line in lines:
                    if line.strip().startswith("```"):
                        in_code_block = not in_code_block
                        continue
                    if in_code_block or (not line.strip().startswith("```")):
                        json_lines.append(line)

                content = "\n".join(json_lines).strip()

            # Parse JSON
            data = json.loads(content)

            # Validate with Pydantic
            return response_model(**data)

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {e}\nResponse: {response.content}")
            raise ProviderError(
                f"Invalid JSON response: {e}",
                provider="gemini",
                original_error=e
            )
        except ValidationError as e:
            logger.error(f"Validation failed: {e}\nData: {data}")
            raise ProviderError(
                f"Response doesn't match schema: {e}",
                provider="gemini",
                original_error=e
            )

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

        Useful for CLI tools and simple scripts.

        Args:
            prompt: User prompt
            system_prompt: System instructions
            temperature: Sampling temperature
            max_tokens: Maximum output tokens
            **kwargs: Additional parameters

        Returns:
            AIResponse with generated content
        """
        # Run async method in sync context
        return asyncio.run(
            self.generate(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
        )

    def _estimate_cost(self, tokens: int) -> float:
        """
        Estimate cost for token usage.

        Gemini pricing (as of Jan 2025):
        - Flash: $0.075 per 1M input tokens, $0.30 per 1M output
        - Pro: $1.25 per 1M input tokens, $5.00 per 1M output

        For simplicity, we use average cost.

        Args:
            tokens: Total token count

        Returns:
            Estimated cost in USD
        """
        if "flash" in self.model.lower():
            avg_cost_per_million = 0.1875  # Average of input/output
        elif "pro" in self.model.lower():
            avg_cost_per_million = 3.125
        else:
            avg_cost_per_million = 0.1875  # Default to Flash pricing

        return (tokens / 1_000_000) * avg_cost_per_million


# Convenience function for quick testing
async def test_gemini(api_key: str):
    """
    Test Gemini provider functionality.

    Args:
        api_key: Google AI API key
    """
    from src.models.job_description import ParsedRequirements

    provider = GeminiProvider(api_key)

    print("Testing basic generation...")
    response = await provider.generate(
        "Explain what RAG (Retrieval-Augmented Generation) is in one sentence."
    )
    print(f"Response: {response.content}")
    print(f"Tokens: {response.total_tokens}, Cost: ${response.cost_estimate:.4f}\n")

    print("Testing structured generation...")
    job_desc = """
    We're looking for a Senior Python Engineer with 5+ years experience.
    Must have: Python, AWS, Docker, Kubernetes
    Nice to have: Terraform, Go
    Responsibilities: Design scalable systems, mentor junior engineers
    """

    parsed = await provider.generate_structured(
        prompt=f"Extract requirements from this job description:\n\n{job_desc}",
        response_model=ParsedRequirements
    )
    print(f"Required skills: {parsed.required_skills}")
    print(f"Preferred skills: {parsed.preferred_skills}")
    print(f"Years experience: {parsed.years_experience}")
    print("✓ Gemini provider test completed!")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        asyncio.run(test_gemini(sys.argv[1]))
    else:
        print("Usage: python gemini_provider.py <API_KEY>")
