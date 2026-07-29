from agents.scam_agent.agent import ScamAgent
from agents.scam_agent.models import ScamAgentInput


def run_test(title: str, message: str):
    print("=" * 80)
    print(title)
    print("=" * 80)

    agent = ScamAgent()

    input_data = ScamAgentInput(
        call_transcript=message,
        sms="",
        email="",
        whatsapp_chat=""
    )

    result = agent.execute(input_data)

    if result.error:
        print("\nERROR:")
        print(result.error)
    else:
        print(result.output.model_dump_json(indent=4))

    print("\n")


def main():

    # --------------------------------------------------------
    # Test Case 1 - KYC Scam
    # --------------------------------------------------------
    run_test(
        "TEST CASE 1 : KYC SCAM",
        """
Hello Sir,

Your bank KYC has expired.

Your account will be blocked today.

Please share the OTP immediately.

Install AnyDesk so we can verify your account.
"""
    )

    # --------------------------------------------------------
    # Test Case 2 - OTP Scam
    # --------------------------------------------------------
    run_test(
        "TEST CASE 2 : OTP SCAM",
        """
I am calling from SBI.

We have detected suspicious activity.

Please tell me the OTP you just received.

Do not share this with anyone.
"""
    )

    # --------------------------------------------------------
    # Test Case 3 - QR Code Scam
    # --------------------------------------------------------
    run_test(
        "TEST CASE 3 : QR CODE SCAM",
        """
You have won a cashback.

Scan this QR Code to receive ₹10,000 instantly.

Complete the payment verification immediately.
"""
    )

    # --------------------------------------------------------
    # Test Case 4 - Refund Scam
    # --------------------------------------------------------
    run_test(
        "TEST CASE 4 : REFUND SCAM",
        """
Amazon Support here.

Your refund has been approved.

Click the below link and enter your debit card details.

You will receive the refund within 5 minutes.
"""
    )

    # --------------------------------------------------------
    # Test Case 5 - Lottery Scam
    # --------------------------------------------------------
    run_test(
        "TEST CASE 5 : LOTTERY SCAM",
        """
Congratulations!!

You have won ₹25 Lakhs.

Pay ₹5,000 as processing fees.

Claim your prize immediately.
"""
    )

    # --------------------------------------------------------
    # Test Case 6 - Fake Customer Care
    # --------------------------------------------------------
    run_test(
        "TEST CASE 6 : FAKE CUSTOMER CARE",
        """
Hello.

I am calling from PhonePe Customer Care.

Your account has been suspended.

Install TeamViewer so I can resolve the issue.

Share the OTP after installation.
"""
    )

    # --------------------------------------------------------
    # Test Case 7 - Genuine Conversation
    # --------------------------------------------------------
    run_test(
        "TEST CASE 7 : GENUINE MESSAGE",
        """
Hi Manikandan,

Your electricity bill of ₹785 has been successfully paid.

Transaction ID:
TXN98562314

Thank you for using our services.

Have a nice day.
"""
    )


if __name__ == "__main__":
    main()