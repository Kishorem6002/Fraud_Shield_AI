import json

from .agent import AlertAgent


def main():

    state = {

        "transaction_result": {
            "agent": "transaction_agent",
            "status": "SUCCESS",
            "risk": 92,
            "reason": [
                "Large transaction amount",
                "Unknown merchant"
            ]
        },

        "device_result": {
            "agent": "device_agent",
            "status": "SUCCESS",
            "risk": 88,
            "reason": [
                "VPN detected",
                "New device"
            ]
        },

        "graph_result": {
            "agent": "graph_agent",
            "status": "SUCCESS",
            "risk": 94,
            "reason": [
                "Money mule network detected"
            ]
        },

        "scam_result": {
            "agent": "scam_agent",
            "status": "SUCCESS",
            "risk": 97,
            "reason": [
                "OTP phishing detected"
            ]
        },

        "risk_result": {
            "agent": "risk_agent",
            "status": "SUCCESS",
            "overall_risk": 96,
            "risk_level": "HIGH",
            "decision": "BLOCK",
            "confidence": 0.99,
            "reason": [
                "High confidence fraud"
            ],
            "recommendation": "Block transaction immediately."
        }

    }

    agent = AlertAgent()

    result = agent.execute(state)

    print("\n" + "=" * 80)
    print("ALERT AGENT OUTPUT")
    print("=" * 80)

    print(json.dumps(result["alert_result"], indent=4))


if __name__ == "__main__":
    main()