"""
LLM Service

This module provides a single shared LLM instance
for all agents in the FraudShield AI workflow.
"""

from langchain_ollama import ChatOllama


class LLMService:
    """Singleton service for the application's LLM."""

    def __init__(self):
        
        self._llm = ChatOllama(
            model="qwen2.5:7b",
            temperature=0.0,
        )

    @property
    def llm(self) -> ChatOllama:
        """Return the shared LLM instance."""
        return self._llm


# Singleton instance
_llm_service = LLMService()

# Export the shared LLM
llm = _llm_service.llm