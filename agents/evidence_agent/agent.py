from agents.base_agent import BaseAgent
from agents.evidence_agent.models import EvidenceResult


class EvidenceAgent(BaseAgent):
    """
    Collects all outputs from previous agents into
    a single evidence package.

    No AI reasoning.
    No LLM calls.
    """

    def __init__(self):
        super().__init__("evidence_agent")

    def run(self, state):

        alert_result = state.get("alert_result", {})
        workflow = state.get("workflow_execution", {})

        result = EvidenceResult(
            incident_id=(
                alert_result.get("result", {}).get("incident_id")
                if alert_result else None
            ),
            risk_level=(
                state.get("risk_result", {}).get("risk_level")
            ),
            evidence={
                "transaction": state.get("transaction_result"),
                "device": state.get("device_result"),
                "graph": state.get("graph_result"),
                "scam": state.get("scam_result"),
                "risk": state.get("risk_result"),
                "alert": state.get("alert_result"),
                "workflow": workflow,
            }
        )

        return result.model_dump()

    def update_state(self, state, result):
        state["evidence_result"] = result
        return state