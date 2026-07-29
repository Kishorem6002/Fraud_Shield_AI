"""State-flow integration test with a realistic, case-scoped investigation."""

from agents.coordinator_agent.agent import CoordinatorAgent
from agents.registry import AGENT_REGISTRY
from agents.scam_agent.agent import ScamAgent


class ResponseLLM:
    def generate(self, _: str) -> dict:
        return {
            "fraud_type": "Investment Scam", "confidence": 0.84,
            "findings": [{
                "evidence_id": "payment.whatsapp_chat", "quote": "guaranteed 5X returns",
                "observation": "The chat promises guaranteed investment returns.",
            }],
            "explanation": "The conclusion is limited to the cited chat statement.",
        }


class ResultAgent:
    def __init__(self, key: str, result: dict) -> None:
        self.key, self.result = key, result

    def execute(self, state: dict) -> dict:
        state[self.key] = self.result
        return state


def test_coordinator_preserves_case_evidence_through_risk_alert_and_execution(monkeypatch) -> None:
    """Every stage consumes outputs derived from the same supplied investigation."""
    original = dict(AGENT_REGISTRY)
    try:
        monkeypatch.setitem(AGENT_REGISTRY, "transaction_agent", ResultAgent("transaction_result", {"risk_score": 72, "reasons": ["Case transaction flagged"]}))
        monkeypatch.setitem(AGENT_REGISTRY, "device_agent", ResultAgent("device_result", {"risk_level": "LOW", "indicators": []}))
        monkeypatch.setitem(AGENT_REGISTRY, "graph_agent", ResultAgent("graph_result", {"risk_level": "LOW", "indicators": []}))
        monkeypatch.setitem(AGENT_REGISTRY, "scam_agent", ScamAgent(llm=ResponseLLM()))
        monkeypatch.setitem(AGENT_REGISTRY, "risk_agent", ResultAgent("risk_result", {"decision": "BLOCK", "risk_level": "HIGH", "reason": ["Cited scam evidence"]}))
        monkeypatch.setitem(AGENT_REGISTRY, "alert_agent", ResultAgent("alert_result", {"result": {"incident_id": "INC-CASE-001", "workflow": []}}))
        monkeypatch.setitem(AGENT_REGISTRY, "workflow_executor", ResultAgent("workflow_execution", {"status": "SUCCESS", "incident_id": "INC-CASE-001"}))

        state = {
            "payment": {
                "sender": "customer@upi", "receiver": "investment@upi", "amount": 185000,
                "whatsapp_chat": "Advisor: Pay today for guaranteed 5X returns.",
            }, "device": {},
            "execution_plan": {"execute": ["transaction_agent", "device_agent", "graph_agent", "scam_agent", "risk_agent", "alert_agent", "workflow_executor"]},
        }
        result = CoordinatorAgent().execute(state)

        assert result["scam_result"]["evidence"][0]["evidence_id"] == "payment.whatsapp_chat"
        assert result["risk_result"]["reason"] == ["Cited scam evidence"]
        assert result["alert_result"]["result"]["incident_id"] == result["workflow_execution"]["incident_id"]
    finally:
        AGENT_REGISTRY.clear()
        AGENT_REGISTRY.update(original)
