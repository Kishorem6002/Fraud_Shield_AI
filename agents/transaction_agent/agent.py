from agents.base_agent import BaseAgent

from agents.state import FraudState

from agents.transaction_agent.service import TransactionService


class TransactionAgent(BaseAgent):

    def __init__(self):

        super().__init__("Transaction Agent")

        self.service = TransactionService()

    def run(self, state: FraudState):

        payment = state["payment"]

        return self.service.analyze(payment)

    def update_state(self, state: FraudState, result):

        state["transaction_result"] = result.model_dump()

        state["workflow_status"] = "TRANSACTION_COMPLETED"

        return state