import json
import sys
from json import JSONDecodeError
from pathlib import Path
from typing import Any

from graph.workflow import build_workflow


BASE_DIR = Path(__file__).resolve().parent
DEMO_DATA_DIR = BASE_DIR / "demo_data"
DEFAULT_CASE = "fraud_case_2.json"
REQUIRED_TOP_LEVEL_FIELDS = ("payment", "device")
REQUIRED_PAYMENT_FIELDS = ("sender", "receiver", "amount")


def load_case(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Case file must contain one JSON object.")

    return data


def resolve_case_path(filename: str | None) -> Path:
    case_name = filename or DEFAULT_CASE
    case_path = Path(case_name)

    if not case_path.is_absolute():
        case_path = DEMO_DATA_DIR / case_path.name

    return case_path


def validate_state(state: dict) -> None:
    missing_fields = [
        field for field in REQUIRED_TOP_LEVEL_FIELDS if field not in state
    ]

    if missing_fields:
        raise ValueError(
            "Missing required state fields: "
            + ", ".join(missing_fields)
        )

    payment = state.get("payment")
    if not isinstance(payment, dict):
        raise ValueError("Field 'payment' must be a JSON object.")

    device = state.get("device")
    if not isinstance(device, dict):
        raise ValueError("Field 'device' must be a JSON object.")

    missing_payment_fields = [
        field for field in REQUIRED_PAYMENT_FIELDS if field not in payment
    ]

    if missing_payment_fields:
        raise ValueError(
            "Missing required payment fields: "
            + ", ".join(missing_payment_fields)
        )


def prepare_initial_state(case_data: dict) -> dict:
    state = dict(case_data)

    state.setdefault("execution_plan", None)
    state.setdefault("transaction_result", None)
    state.setdefault("device_result", None)
    state.setdefault("graph_result", None)
    state.setdefault("scam_result", None)
    state.setdefault("risk_result", None)
    state.setdefault("mail_analysis_result", None)
    state.setdefault("alert_result", None)
    state.setdefault("report_result", None)
    state.setdefault("evidence_result", None)
    state.setdefault("workflow_execution", None)
    state.setdefault("communications", None)
    state.setdefault("attachments", None)
    state.setdefault("audio_file", None)
    state.setdefault("workflow_status", "STARTED")

    validate_state(state)
    return state


def format_amount(value: Any) -> str:
    if value in (None, ""):
        return "N/A"

    try:
        return f"₹{int(value):,}"
    except (TypeError, ValueError):
        return f"₹{value}"


def format_percent(value: Any) -> str:
    if value in (None, ""):
        return "N/A"

    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)

    if 0 <= number <= 1:
        number *= 100

    return f"{number:.0f}%"


def get_nested(data: dict, *keys: str, default: Any = "N/A") -> Any:
    current: Any = data

    for key in keys:
        if not isinstance(current, dict):
            return default
        current = current.get(key)

    return current if current not in (None, "", []) else default


def agent_status(state: dict, agent_name: str, result_key: str | None) -> str:
    if agent_name == "planner_agent":
        return "Completed" if state.get("execution_plan") else "Not Completed"

    if agent_name == "coordinator_agent":
        return (
            "Completed"
            if state.get("workflow_status") in {"COMPLETED", "COMPLETED_WITH_ERRORS"}
            else "Not Completed"
        )

    if result_key == "workflow_execution":
        return "Completed" if state.get("workflow_execution") else "Not Completed"

    return "Completed" if state.get(result_key or "") else "Not Completed"


def print_line(character: str = "=") -> None:
    print(character * 62)


def print_summary(state: dict) -> None:
    payment = state.get("payment", {})
    scam_result = state.get("scam_result", {}) or {}
    risk_result = state.get("risk_result", {}) or {}

    print()
    print_line()
    print("FraudShield AI")
    print("Autonomous Multi-Agent Fraud Detection System")
    print_line()
    print()
    print("Scenario")
    print()
    print("Customer")
    print(get_nested(payment, "customer_name", default="Customer"))
    print()
    print("Transaction")
    print(format_amount(payment.get("amount")))
    print()
    print("Merchant")
    print(get_nested(payment, "merchant", default="N/A"))
    print()
    print("Fraud Type")
    print(get_nested(scam_result, "fraud_type", default="N/A"))
    print()
    print_line()
    print()

    agent_results = (
        ("Planner Agent", "planner_agent", None),
        ("Coordinator Agent", "coordinator_agent", None),
        ("Transaction Agent", "transaction_agent", "transaction_result"),
        ("Device Agent", "device_agent", "device_result"),
        ("Scam Agent", "scam_agent", "scam_result"),
        ("Graph Agent", "graph_agent", "graph_result"),
        ("Mail Analysis Agent", "mail_analysis_agent", "mail_analysis_result"),
        ("Risk Agent", "risk_agent", "risk_result"),
        ("Alert Agent", "alert_agent", "alert_result"),
        ("Workflow Executor", "workflow_executor", "workflow_execution"),
    )

    for display_name, agent_name, result_key in agent_results:
        print(display_name)
        print(agent_status(state, agent_name, result_key))
        print()

    decision = get_nested(risk_result, "decision", default="N/A")
    transaction_status = "BLOCKED" if decision == "BLOCK" else decision
    incident_id = get_nested(
        state,
        "workflow_execution",
        "incident_id",
        default=get_nested(
            state,
            "alert_result",
            "result",
            "incident_id",
            default="N/A",
        ),
    )

    print_line()
    print()
    print("FINAL RESULT")
    print()
    print("Transaction")
    print(transaction_status)
    print()
    print("Overall Risk")
    print(format_percent(get_nested(risk_result, "overall_risk", default="N/A")))
    print()
    print("Money Protected")
    print(format_amount(payment.get("amount")))
    print()
    print("Incident ID")
    print(incident_id)
    print()
    print_line()


def run(case_filename: str | None = None) -> int:
    case_path = resolve_case_path(case_filename)

    try:
        case_data = load_case(case_path)
        initial_state = prepare_initial_state(case_data)
    except FileNotFoundError:
        print(f"Case file not found: {case_path}")
        print("Place JSON demo cases inside the demo_data directory.")
        return 1
    except JSONDecodeError as error:
        print(f"Invalid JSON in case file: {case_path}")
        print(f"Details: {error}")
        return 1
    except ValueError as error:
        print(f"Invalid fraud case: {error}")
        return 1

    try:
        workflow = build_workflow()
        final_state = workflow.invoke(initial_state)
    except Exception as error:
        print("FraudShield AI execution failed.")
        print(f"Details: {error}")
        return 1

    print_summary(final_state)
    return 0


def main() -> int:
    case_filename = sys.argv[1] if len(sys.argv) > 1 else None
    return run(case_filename)


if __name__ == "__main__":
    raise SystemExit(main())
