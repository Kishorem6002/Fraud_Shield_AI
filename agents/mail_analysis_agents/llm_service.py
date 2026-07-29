from langchain_ollama import ChatOllama


class MailLLMService:
    """Dedicated LLM for Mail Analysis Agent."""

    def __init__(self):
        self._llm = ChatOllama(
            model="qwen2.5:3b",
            temperature=0.0,
            format="json",          # Force JSON output
        )

    @property
    def llm(self):
        return self._llm


_mail_llm = MailLLMService()

llm = _mail_llm.llm