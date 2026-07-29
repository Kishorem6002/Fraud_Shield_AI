import json

from langchain_core.messages import HumanMessage, SystemMessage

from services.llm_service import llm

from agents.transaction_agent.models import TransactionResult
from agents.transaction_agent.prompt import SYSTEM_PROMPT


class TransactionService:

    def __init__(self):
        self.llm = llm.with_structured_output(TransactionResult)

    def analyze(self, payment: dict) -> TransactionResult:

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(
                content=f"""
Analyze the following transaction.

Transaction:

{json.dumps(payment, indent=4)}

Return the analysis in the required JSON schema.
"""
            ),
        ]

        result = self.llm.invoke(messages)

        return result