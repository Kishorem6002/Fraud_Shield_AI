from agents.transaction_agent.agent import TransactionAgent


def main():

    state = {
        "payment": {
            "transaction_id": "TXN1001",
            "amount": 120000,
            "payment_method": "UPI",
            "sender": "Alice",
            "receiver": "fraud@ybl",
            "merchant": "Unknown",
            "timestamp": "2026-07-28T10:45:00"
        },
        "transaction_result": None,
        "workflow_status": "START"
    }

    agent = TransactionAgent()

    state = agent.execute(state)

    print("\nTransaction Analysis")
    print("=" * 60)

    print(state["transaction_result"])


if __name__ == "__main__":
    main()