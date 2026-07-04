from abc import ABC, abstractmethod

from app.core.logging import get_logger

logger = get_logger(__name__)


class LLMService(ABC):
    """Abstract base class for LLM services."""

    @abstractmethod
    def generate_answer(self, prompt: str) -> str:
        """Generate answer from prompt."""
        pass


class GroqLLMService(LLMService):
    """Groq LLM service using the ChatGroq API (langchain_groq).

    This implementation assumes a pinned dependency that provides
    langchain_groq.ChatGroq and langchain_core.messages.HumanMessage.
    It uses ChatGroq.invoke(...) and returns response.content.
    A small retry + timeout wrapper is included.
    """

    def __init__(self, api_key: str, model: str = "llama-3.3-70b-versatile", *, timeout: int = 30, retries: int = 2) -> None:
        if not api_key:
            raise ValueError("Groq API key is required for Groq LLM provider")
        self._api_key = api_key
        self._model = model
        self._timeout = timeout
        self._retries = max(0, int(retries))

        try:
            # Direct import of ChatGroq and HumanMessage from pinned packages
            from langchain_groq import ChatGroq
            from langchain_core.messages import HumanMessage
        except Exception as e:
            logger.error("Failed to import ChatGroq or HumanMessage. Ensure langchain_groq and langchain_core are installed.", extra={"error": str(e)})
            raise

        # store HumanMessage class for runtime use
        self._HumanMessage = HumanMessage

        # initialize ChatGroq client — pass explicit api key param name expected by the pinned package
        try:
            self._llm = ChatGroq(model=self._model, groq_api_key=self._api_key, temperature=0)
        except TypeError:
            # Fallback to env var style if constructor differs
            import os

            os.environ.setdefault("GROQ_API_KEY", self._api_key)
            self._llm = ChatGroq(model=self._model, temperature=0)

    def generate_answer(self, prompt: str) -> str:
        """Generate an answer for the prompt using ChatGroq.invoke and return response.content.

        Retries on exception with exponential backoff. Uses a thread timeout to bound execution time.
        """
        from concurrent.futures import ThreadPoolExecutor, TimeoutError
        import time

        messages = [self._HumanMessage(content=prompt)]

        last_exc: Exception | None = None
        for attempt in range(self._retries + 1):
            try:
                # Run invoke in a worker thread so it can be timed out reliably on Windows
                with ThreadPoolExecutor(max_workers=1) as ex:
                    future = ex.submit(self._llm.invoke, messages)
                    response = future.result(timeout=self._timeout)

                # Prefer response.content when available
                content = getattr(response, "content", None)
                if isinstance(content, str):
                    return content

                # Fallback to str(response)
                return str(response)

            except TimeoutError as te:
                logger.error("Groq LLM request timed out", extra={"attempt": attempt, "timeout": self._timeout})
                last_exc = te
            except Exception as e:
                logger.error("Groq LLM invocation failed", extra={"attempt": attempt, "error": str(e)})
                last_exc = e

            # backoff before retrying
            if attempt < self._retries:
                backoff = 2 ** attempt
                time.sleep(backoff)

        # all attempts failed
        logger.error("All Groq LLM attempts failed", extra={"retries": self._retries, "prompt_length": len(prompt)})
        raise last_exc or RuntimeError("Groq LLM failed without exception")
