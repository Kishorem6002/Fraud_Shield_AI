import json

from .agent import CoordinatorAgent


def main():

    state = {

        "payment": {
            "amount": 85000,
            "merchant": "Unknown Merchant",
            "payment_method": "UPI",
            "sender_account": "ACC1001",
            "receiver_account": "ACC9009"
        },

        "device": {
            "device_id": "DEV123",
            "os": "Android",
            "browser": "Chrome",
            "vpn": True,
            "rooted": False
        },

        "message": """
Dear Customer,

Your KYC has expired.

Click the below link immediately.

Failure to verify within 30 minutes will permanently block your account.

Share the OTP to complete verification.

-RBI Support
"""
    }

    coordinator = CoordinatorAgent()

    result = coordinator.execute(state)

    print("\n" + "=" * 80)
    print("FINAL FRAUD STATE")
    print("=" * 80)

    print(json.dumps(result, indent=4))


if __name__ == "__main__":
    main()