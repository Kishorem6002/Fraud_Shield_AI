"""
Mail Analysis Agent Test

Runs the Mail Analysis Agent independently.

Usage:
    python -m agents.mail_analysis_agents.test
"""

import json

from agents.mail_analysis_agents.agent import MailAnalysisAgent
from agents.state import FraudState


def main():

    print("=" * 80)
    print("MAIL ANALYSIS AGENT TEST")
    print("=" * 80)

    # Minimal shared state
    state: FraudState = {
        "execution_plan": {
            "mail_time_window_hours": 24
        }
    }

    agent = MailAnalysisAgent()

    state = agent.execute(state)

    print("\n" + "=" * 80)
    print("FINAL OUTPUT")
    print("=" * 80)

    print(
        json.dumps(
            state.get("mail_analysis_result", {}),
            indent=4,
            default=str
        )
    )


if __name__ == "__main__":
    main()