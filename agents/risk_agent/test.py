import json

from .agent import RiskAgent
from agents.state import FraudState


def main():

    
    state: FraudState = {

        "transaction_result": {
            "agent": "transaction_agent",
            "status": "SUCCESS",
            "risk": 30,
            "risk_level": "LOW",
            "confidence": 0.91,
            "reason": [
                "Normal transaction amount",
                "Trusted merchant"
            ]
        },

        "device_result": {
            "agent": "device_agent",
            "status": "SUCCESS",
            "risk": 72,
            "risk_level": "HIGH",
            "confidence": 0.93,
            "reason": [
                "New Device",
                "VPN Detected",
                "5 Failed Login Attempts"
            ]
        },

        "graph_result": {
            "agent": "graph_agent",
            "status": "SUCCESS",
            "summary": "Device shared with multiple suspicious accounts.",
            "suspicious": True,
            "confidence": 0.94,
            "risk_level": "HIGH",
            "indicators": [
                "Shared Device",
                "Fraud Ring",
                "Money Mule"
            ],
            "reasoning": "Graph connections indicate coordinated fraud.",
            "recommendation": "Investigate linked accounts."
        },

        "scam_result": {
            "agent": "scam_agent",
            "status": "SUCCESS",
            "risk": 99,
            "fraud_type": "KYC Scam",
            "confidence": 0.99,
            "reason": [
                "Urgency",
                "OTP Request",
                "Fake RBI Notice"
            ],
            "data": {
                "explanation": "Classic phishing message."
            }
        }
    }

    agent = RiskAgent()

    result = agent.execute(state)

    print("=" * 80)
    print("RISK AGENT RESULT")
    print("=" * 80)

    print(json.dumps(
        result["risk_result"],
        indent=4
    ))


if __name__ == "__main__":
    main()