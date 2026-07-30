# FinGuard AI — LLM Service
#
# Unified LLM interface with Groq as primary and Gemini as fallback.
# GeminiDecisionTool depends only on this service — never on a specific SDK.

import logging
import time
from typing import Optional

from app.config.config import get_settings

logger = logging.getLogger(__name__)


class LLMUnavailableError(Exception):
    """Raised when both Groq and Gemini are unavailable or fail."""


# Keep the old name as an alias so existing imports don't break
GeminiUnavailableError = LLMUnavailableError


class LLMService:
    """
    Sends prompts to an LLM and returns raw text responses.

    Strategy:
        1. Try Groq (llama-3.3-70b-versatile) — fast, generous free tier
        2. If Groq fails, try Gemini as fallback
        3. If both fail, raise LLMUnavailableError

    Contains no business logic or prompt construction.
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        self._groq_client = None
        self._gemini_client = None
        self._initialise()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(self, prompt: str) -> str:
        """
        Send a prompt to the best available LLM and return the response.

        Tries Groq first, falls back to Gemini automatically.

        Args:
            prompt: Full prompt string to send.

        Returns:
            Raw response text.

        Raises:
            LLMUnavailableError: If all configured LLMs fail.
        """
        errors = []

        # ── Primary: Groq ─────────────────────────────────────────────
        if self._groq_client is not None:
            try:
                return self._call_groq(prompt)
            except Exception as exc:
                logger.warning(f"LLMService: Groq failed — {exc}. Trying Gemini fallback.")
                errors.append(f"Groq: {exc}")

        # ── Fallback: Gemini ──────────────────────────────────────────
        if self._gemini_client is not None:
            try:
                return self._call_gemini(prompt)
            except Exception as exc:
                logger.warning(f"LLMService: Gemini failed — {exc}.")
                errors.append(f"Gemini: {exc}")

        raise LLMUnavailableError(
            f"All LLM providers failed. Errors: {' | '.join(errors) or 'No providers configured.'}"
        )

    def is_available(self) -> bool:
        """Return True if at least one LLM provider is initialised."""
        return self._groq_client is not None or self._gemini_client is not None

    # ------------------------------------------------------------------
    # Private callers
    # ------------------------------------------------------------------

    def _call_groq(self, prompt: str) -> str:
        """Send prompt to Groq and return response text."""
        logger.info(f"LLMService: Sending prompt to Groq ({self._settings.groq_model})")
        start = time.time()

        response = self._groq_client.chat.completions.create(
            model=self._settings.groq_model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=self._settings.groq_max_tokens,
            temperature=self._settings.groq_temperature,
        )

        elapsed = time.time() - start
        text = response.choices[0].message.content
        logger.info(f"LLMService: Groq response received in {elapsed:.2f}s")
        return text

    def _call_gemini(self, prompt: str) -> str:
        """Send prompt to Gemini and return response text."""
        from google.genai import types

        logger.info(f"LLMService: Sending prompt to Gemini ({self._settings.gemini_model})")
        start = time.time()

        response = self._gemini_client.models.generate_content(
            model=self._settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                max_output_tokens=self._settings.gemini_max_tokens,
                temperature=self._settings.gemini_temperature,
            ),
        )

        elapsed = time.time() - start
        logger.info(f"LLMService: Gemini response received in {elapsed:.2f}s")
        return response.text

    # ------------------------------------------------------------------
    # Initialisation
    # ------------------------------------------------------------------

    def _initialise(self) -> None:
        """Initialise all configured LLM clients."""
        self._init_groq()
        self._init_gemini()

        if not self.is_available():
            logger.warning("LLMService: No LLM providers configured — rule-based fallback will be used")

    def _init_groq(self) -> None:
        """Initialise Groq client if API key is configured."""
        if not self._settings.is_groq_configured():
            logger.info("LLMService: GROQ_API_KEY not set — Groq disabled")
            return
        try:
            from groq import Groq
            self._groq_client = Groq(api_key=self._settings.groq_api_key)
            logger.info(f"LLMService: Groq initialised — model={self._settings.groq_model}")
        except Exception as exc:
            logger.error(f"LLMService: Groq initialisation failed — {exc}")
            self._groq_client = None

    def _init_gemini(self) -> None:
        """Initialise Gemini client if API key is configured."""
        if not self._settings.is_gemini_configured():
            logger.info("LLMService: GEMINI_API_KEY not set — Gemini disabled")
            return
        try:
            from google import genai
            self._gemini_client = genai.Client(api_key=self._settings.gemini_api_key)
            logger.info(f"LLMService: Gemini initialised — model={self._settings.gemini_model}")
        except Exception as exc:
            logger.error(f"LLMService: Gemini initialisation failed — {exc}")
            self._gemini_client = None


# Backward-compatible alias — existing code that imports GeminiService still works
GeminiService = LLMService
