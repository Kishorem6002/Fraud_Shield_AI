"""
Planner Agent Test
"""

from agents.planner_agent.planner import Planner


def main():

    planner = Planner()

    payment = {
        "amount": 50000,
        "sender": "Alice",
        "receiver": "fraud@ybl",
        "payment_method": "UPI",
        "device_id": "ANDROID_12345",
        "call_transcript": None
    }

    print("\nTesting Planner Agent...")
    print("=" * 60)

    plan = planner.create_plan(payment)

    print("\nExecution Plan")
    print("=" * 60)
    print(plan.model_dump_json(indent=4))


if __name__ == "__main__":
    main()