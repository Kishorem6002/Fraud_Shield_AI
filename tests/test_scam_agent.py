"""Scam Agent tests using investigation-state evidence and no network calls."""

from typing import Any

from agents.scam_agent.agent import ScamAgent


class RecordedResponseLLM:
    """Represents a deterministic response captured from the investigation path."""

    def __init__(self, response: dict[str, Any]) -> None:
        self.response = response
        self.prompt = ""

    def generate(self, prompt: str) -> dict[str, Any]:
        self.prompt = prompt
        return self.response


def test_scam_agent_cites_actual_investigation_evidence() -> None:
    llm = RecordedResponseLLM({
        "fraud_type": "OTP Scam",
        "confidence": 0.88,
        "findings": [{
            "evidence_id": "payment.sms",
            "quote": "share the OTP",
            "observation": "The SMS requests an OTP.",
        }],
        "explanation": "The conclusion is based on the cited SMS text.",
    })
    state = {
        "payment": {
            "sender": "customer@bank", "receiver": "merchant@upi", "amount": 41250,
            "sms": "For verification, please share the OTP sent to your phone.",
        },
        "device": {},
    }

    result = ScamAgent(llm=llm).execute(state)["scam_result"]

    assert result["status"] == "SUCCESS"
    assert result["fraud_type"] == "OTP Scam"
    assert result["evidence"][0]["evidence_id"] == "payment.sms"
    assert "share the OTP" in llm.prompt


def test_scam_agent_returns_required_insufficient_evidence_result() -> None:
    result = ScamAgent(llm=RecordedResponseLLM({})).execute({"payment": {}, "device": {}})["scam_result"]

    assert result == {
        "agent": "scam_agent", "status": "INSUFFICIENT_EVIDENCE", "risk": 0,
        "fraud_type": "Unknown", "confidence": 0.0,
        "reason": ["Insufficient evidence."], "evidence": [],
        "data": {"explanation": "Insufficient evidence."},
    }


def test_scam_agent_rejects_hallucinated_evidence_quote() -> None:
    llm = RecordedResponseLLM({
        "fraud_type": "OTP Scam", "confidence": 0.9,
        "findings": [{"evidence_id": "payment.sms", "quote": "install remote access", "observation": "Unsupported."}],
        "explanation": "Unsupported claim.",
    })
    result = ScamAgent(llm=llm).execute({
        "payment": {"sms": "Please share the OTP.", "sender": "a", "receiver": "b", "amount": 1}, "device": {},
    })["scam_result"]

    assert result["status"] == "FAILED"
    assert result["fraud_type"] == "Unknown"
