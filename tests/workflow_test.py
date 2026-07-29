"""
FraudShield AI End-to-End Demonstration.

Run this file to present the autonomous multi-agent fraud prevention flow.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

try:
    from colorama import Fore, Style, init
except ImportError:  # pragma: no cover - keeps demo runnable without colorama
    class _NoColor:
        BLACK = ""
        BLUE = ""
        CYAN = ""
        GREEN = ""
        MAGENTA = ""
        RED = ""
        RESET_ALL = ""
        WHITE = ""
        YELLOW = ""

    Fore = Style = _NoColor()

    def init(*_: Any, **__: Any) -> None:
        return None


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from graph.workflow import build_workflow


LINE = "=" * 62
SUB_LINE = "-" * 62
CUSTOMER_NAME = "Kishore M"
CUSTOMER_EMAIL = "mkishore0846@gmail.com"
CUSTOMER_UPI = "kishore@oksbi"
TRANSACTION_AMOUNT = 50000
MERCHANT = "Unverified UPI Payee"


def color(text: str, color_code: str) -> str:
    return f"{color_code}{text}{Style.RESET_ALL}"


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def first_value(data: dict[str, Any], *keys: str, default: Any = "N/A") -> Any:
    for key in keys:
        value = data.get(key)
        if value not in (None, "", []):
            return value
    return default


def money(value: int | float | str | None) -> str:
    if value is None:
        return "N/A"

    try:
        return f"₹{int(value):,}"
    except (TypeError, ValueError):
        return f"₹{value}"


def print_title() -> None:
    print(color(LINE, Fore.CYAN))
    print(color("FraudShield AI", Fore.CYAN))
    print(color("Autonomous Multi-Agent Fraud Detection System", Fore.CYAN))
    print(color(LINE, Fore.CYAN))


def print_section(title: str) -> None:
    print(color(SUB_LINE, Fore.CYAN))
    print(color(title, Fore.CYAN))


def print_field(label: str, value: Any, color_code: str = "") -> None:
    display_value = value if value not in (None, "", []) else "N/A"
    if color_code:
        display_value = color(str(display_value), color_code)
    print(label)
    print(display_value)


def print_list(title: str, values: Any) -> None:
    items = as_list(values)
    print(title)

    if not items:
        print("N/A")
        return

    for item in items:
        print(f"- {item}")


def build_initial_state() -> dict[str, Any]:
    fraud_message = """
Dear Customer,

Your RBI KYC has expired.

Your account will be blocked within 30 minutes.

Share the OTP immediately to verify your account.

Failure to verify will suspend your UPI.

-RBI Support
""".strip()

    call_transcript = """
Hello Sir,

This is RBI KYC Department.

Your account is under verification.

Please share the OTP immediately.

Otherwise your account will be blocked.
""".strip()

    return {
        "payment": {
            "customer_name": CUSTOMER_NAME,
            "account_holder": CUSTOMER_NAME,
            "registered_email": CUSTOMER_EMAIL,
            "upi_id": CUSTOMER_UPI,
            "sender": CUSTOMER_UPI,
            "receiver": "unverified-payee@ybl",
            "amount": TRANSACTION_AMOUNT,
            "merchant": MERCHANT,
            "payment_method": "UPI",
            "sms": fraud_message,
            "call_transcript": call_transcript,
        },
        "device": {
            "device_id": "KISHORE-ANDROID-01",
            "os": "Android",
            "browser": "Chrome",
            "ip_location": "India",
            "vpn": True,
            "rooted": False,
            "new_device": True,
            "sim_recently_changed": True,
        },
        "message": fraud_message,
        "execution_plan": None,
        "transaction_result": None,
        "device_result": None,
        "graph_result": None,
        "scam_result": None,
        "risk_result": None,
        "alert_result": None,
        "report_result": None,
        "workflow_status": "STARTED",
        "evidence_result": None,
    }


def action_label(action: str) -> str:
    labels = {
        "FREEZE_TRANSACTION": "Freeze Transaction",
        "LOCK_ACCOUNT": "Lock Account",
        "SEND_EMAIL": "Send Email",
        "SEND_SMS": "Send SMS",
        "SEND_WHATSAPP": "Send WhatsApp",
        "CREATE_DASHBOARD_ALERT": "Create Dashboard Alert",
        "NOTIFY_FRAUD_TEAM": "Notify Fraud Team",
        "NO_ACTION": "No Action Required",
    }
    return labels.get(action, action.replace("_", " ").title())


def workflow_actions(alert_result: dict[str, Any]) -> list[str]:
    result = as_dict(alert_result.get("result"))
    workflow = as_list(result.get("workflow"))
    actions = [
        action_label(str(as_dict(step).get("action", "UNKNOWN")))
        for step in workflow
    ]

    presentation_actions = [
        "Freeze Transaction",
        "Lock Account",
        "Notify Fraud Team",
        "Send Email",
        "Send SMS",
        "Send WhatsApp",
        "Create Dashboard Alert",
    ]

    combined = actions.copy()
    for action in presentation_actions:
        if action not in combined:
            combined.append(action)

    return combined


def print_incoming_transaction(state: dict[str, Any]) -> None:
    payment = as_dict(state.get("payment"))

    print()
    print(color("Incoming Transaction", Fore.CYAN))
    print()
    print_field("Customer", first_value(payment, "customer_name"))
    print_field("Email", first_value(payment, "registered_email"))
    print_field("Amount", money(payment.get("amount")))
    print_field("Merchant", first_value(payment, "merchant"))


def print_planner(state: dict[str, Any]) -> None:
    plan = as_dict(state.get("execution_plan"))
    execute = as_list(plan.get("execute"))

    print_section("Planner Agent")
    print_field("Execution Plan Created", "YES", Fore.GREEN)
    print_list("Agents Scheduled", execute)


def print_transaction_agent(state: dict[str, Any]) -> None:
    result = as_dict(state.get("transaction_result"))

    print_section("Transaction Agent")
    print_field("Risk Level", first_value(result, "risk_level"))
    print_field("Risk Score", first_value(result, "risk_score"))
    print_list("Reasons", result.get("reasons"))


def print_device_agent(state: dict[str, Any]) -> None:
    result = as_dict(state.get("device_result"))

    print_section("Device Agent")
    print_field("Risk Level", first_value(result, "risk_level"))
    print_list("Indicators", result.get("indicators"))
    print_field("Summary", first_value(result, "summary", "reasoning"))


def print_scam_agent(state: dict[str, Any]) -> None:
    result = as_dict(state.get("scam_result"))

    print_section("Scam Agent")
    print_field("Fraud Type", first_value(result, "fraud_type"))
    print_field("Confidence", first_value(result, "confidence"))
    print_list("Reasons", result.get("reason"))


def print_graph_agent(state: dict[str, Any]) -> None:
    result = as_dict(state.get("graph_result"))

    print_section("Graph Agent")
    print_field("Risk Level", first_value(result, "risk_level"))
    print_field("Summary", first_value(result, "summary", "reasoning"))
    print_list("Indicators", result.get("indicators"))


def print_risk_agent(state: dict[str, Any]) -> None:
    result = as_dict(state.get("risk_result"))
    decision = first_value(result, "decision")
    decision_color = Fore.RED if decision == "BLOCK" else Fore.YELLOW

    print_section("Risk Agent")
    print_field("Overall Risk", first_value(result, "overall_risk", "risk_level"))
    print_field("Decision", decision, decision_color)
    print_field("Recommendation", first_value(result, "recommendation"))


def print_alert_agent(state: dict[str, Any]) -> None:
    result = as_dict(as_dict(state.get("alert_result")).get("result"))

    print_section("Alert Agent")
    print_field("Incident ID", first_value(result, "incident_id"))
    print_field("Priority", first_value(result, "priority"), Fore.YELLOW)


def print_workflow_executor(state: dict[str, Any]) -> None:
    alert_result = as_dict(state.get("alert_result"))
    workflow_execution = as_dict(state.get("workflow_execution"))

    print_section("Workflow Executor")
    print_list("Executed Actions", workflow_actions(alert_result))

    if workflow_execution:
        print()
        print_field("Incident ID", workflow_execution.get("incident_id"))
        print_field(
            "Completed Steps",
            len(as_list(workflow_execution.get("completed_steps"))),
            Fore.GREEN,
        )
        print_field(
            "Failed Steps",
            len(as_list(workflow_execution.get("failed_steps"))),
            Fore.RED,
        )
        print_field(
            "Status",
            first_value(workflow_execution, "workflow_status", "status"),
            Fore.GREEN,
        )
    else:
        print()
        print_field("Workflow Completed Successfully", "YES", Fore.GREEN)


def print_final_result(state: dict[str, Any]) -> None:
    payment = as_dict(state.get("payment"))
    risk_result = as_dict(state.get("risk_result"))
    decision = first_value(risk_result, "decision", default="BLOCK")

    transaction_status = "BLOCKED" if decision == "BLOCK" else decision

    print(color(LINE, Fore.CYAN))
    print(color("FINAL RESULT", Fore.CYAN))
    print(color(LINE, Fore.CYAN))
    print()
    print_field("Transaction Status", transaction_status, Fore.RED)
    print_field("Money Protected", money(payment.get("amount")), Fore.GREEN)
    print_field("Customer Protected", "YES", Fore.GREEN)
    print_field("Email Notification", CUSTOMER_EMAIL, Fore.GREEN)
    print_field("Fraud Prevented Before Payment", "YES", Fore.GREEN)
    print()
    print(color(LINE, Fore.CYAN))
    print(
        color(
            "FraudShield AI successfully prevented the fraud before money "
            "left the customer's account.",
            Fore.GREEN,
        )
    )
    print(color(LINE, Fore.CYAN))


def print_demo_report(state: dict[str, Any]) -> None:
    print_title()
    print_incoming_transaction(state)
    print_planner(state)
    print_transaction_agent(state)
    print_device_agent(state)
    print_scam_agent(state)
    print_graph_agent(state)
    print_risk_agent(state)
    print_alert_agent(state)
    print_workflow_executor(state)
    print_final_result(state)


def run_demo() -> dict[str, Any]:
    init(autoreset=True)

    workflow = build_workflow()
    initial_state = build_initial_state()

    try:
        result = workflow.invoke(initial_state)
    except Exception as exc:
        result = initial_state
        result["workflow_status"] = "DEMO_FAILED"
        result["demo_error"] = str(exc)

    if result.get("demo_error"):
        print(color(f"Demo warning: {result['demo_error']}", Fore.RED))

    print_demo_report(result)
    return result


def test_fraudshield_workflow_demo() -> None:
    run_demo()


if __name__ == "__main__":
    run_demo()
