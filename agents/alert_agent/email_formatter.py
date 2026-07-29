import json
from datetime import datetime
from typing import Any


def _as_dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list:
    if isinstance(value, list):
        return value
    if value in (None, "", {}):
        return []
    return [value]


def _first_value(data: dict, *keys: str, default: str = "N/A") -> Any:
    for key in keys:
        value = data.get(key)
        if value not in (None, "", []):
            return value
    return default


def _format_amount(value: Any) -> str:
    if value in (None, ""):
        return "N/A"

    try:
        return f"₹{int(value):,}"
    except (TypeError, ValueError):
        return f"₹{value}"


def _clean_customer_text(value: Any) -> str:
    text = str(value).strip()
    for character in "{}[]":
        text = text.replace(character, "")
    return " ".join(text.split())


def _unique_reasons(*reason_groups: Any, limit: int = 5) -> list[str]:
    reasons = []
    seen = set()

    for group in reason_groups:
        for item in _as_list(group):
            text = _clean_customer_text(item)
            key = text.lower()

            if not text or key in seen:
                continue

            reasons.append(text)
            seen.add(key)

            if len(reasons) == limit:
                return reasons

    return reasons


def _alert_result(state: dict) -> dict:
    return _as_dict(_as_dict(state.get("alert_result")).get("result"))


def _workflow_execution(state: dict) -> dict:
    return _as_dict(state.get("workflow_execution"))


def generate_customer_email(state: dict) -> str:
    payment = _as_dict(state.get("payment"))
    risk_result = _as_dict(state.get("risk_result"))
    scam_result = _as_dict(state.get("scam_result"))
    device_result = _as_dict(state.get("device_result"))
    alert_result = _alert_result(state)
    workflow_execution = _workflow_execution(state)

    customer_name = _first_value(
        payment,
        "customer_name",
        "account_holder",
        default="Customer",
    )
    incident_id = _first_value(
        workflow_execution,
        "incident_id",
        default=_first_value(alert_result, "incident_id"),
    )
    amount = _format_amount(payment.get("amount"))
    merchant = _first_value(payment, "merchant", "merchant_name")
    risk_level = _first_value(risk_result, "risk_level", "overall_risk")
    transaction_status = "BLOCKED"

    reasons = _unique_reasons(
        risk_result.get("reason"),
        scam_result.get("reason"),
        device_result.get("indicators"),
    )

    if not reasons:
        reasons = ["Multiple fraud indicators were detected."]

    reason_lines = "\n".join(f"• {reason}" for reason in reasons)

    return f"""
Dear {customer_name}

FraudShield AI successfully protected your account.

------------------------------------

Incident Summary

Incident ID
{incident_id}

Date & Time
{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

Transaction Amount
{amount}

Merchant
{merchant}

Risk Level
{risk_level}

Transaction Status
{transaction_status}

------------------------------------

Why was this blocked?

{reason_lines}

------------------------------------

Actions Taken

✓ Transaction Blocked

✓ Fraud Team Notified

✓ Security Alert Created

✓ Dashboard Updated

------------------------------------

Safety Tips

• Never share OTP.

• RBI will never ask for OTP.

• Contact your bank if needed.

------------------------------------

Regards,

FraudShield AI

Autonomous Multi-Agent Fraud Detection System
""".strip()


def generate_technical_email(state: dict) -> str:
    risk_result = _as_dict(state.get("risk_result"))
    scam_result = _as_dict(state.get("scam_result"))
    device_result = _as_dict(state.get("device_result"))
    graph_result = _as_dict(state.get("graph_result"))
    transaction_result = _as_dict(state.get("transaction_result"))
    workflow_execution = _workflow_execution(state)

    technical_payload = {
        "transaction_analysis": transaction_result,
        "device_analysis": device_result,
        "graph_analysis": graph_result,
        "scam_analysis": scam_result,
        "risk_analysis": risk_result,
        "workflow_execution": workflow_execution,
    }

    return f"""
FraudShield AI Technical Incident Report

Transaction Analysis
{json.dumps(transaction_result, indent=4, default=str)}

Device Analysis
{json.dumps(device_result, indent=4, default=str)}

Graph Analysis
{json.dumps(graph_result, indent=4, default=str)}

Scam Analysis
{json.dumps(scam_result, indent=4, default=str)}

Risk Analysis
{json.dumps(risk_result, indent=4, default=str)}

Workflow Execution
{json.dumps(workflow_execution, indent=4, default=str)}

Confidence
Risk Confidence: {_first_value(risk_result, "confidence")}
Scam Confidence: {_first_value(scam_result, "confidence")}
Device Confidence: {_first_value(device_result, "confidence")}
Graph Confidence: {_first_value(graph_result, "confidence")}

Reasons
{json.dumps(_unique_reasons(
    risk_result.get("reason"),
    scam_result.get("reason"),
    device_result.get("indicators"),
    graph_result.get("indicators"),
), indent=4, default=str)}

Recommendations
Risk Recommendation: {_first_value(risk_result, "recommendation")}
Device Recommendation: {_first_value(device_result, "recommendation")}
Graph Recommendation: {_first_value(graph_result, "recommendation")}

JSON Output
{json.dumps(technical_payload, indent=4, default=str)}
""".strip()
