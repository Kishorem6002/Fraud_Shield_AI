"""
Shared Workflow State
"""

from typing import TypedDict, Optional, Dict, Any


class FraudState(TypedDict):

    payment: Dict[str, Any]

    device: Dict[str, Any]

    execution_plan: Optional[Dict[str, Any]]

    transaction_result: Optional[Dict[str, Any]]

    device_result: Optional[Dict[str, Any]]

    graph_result: Optional[Dict[str, Any]]

    scam_result: Optional[Dict[str, Any]]

    risk_result: Optional[Dict[str, Any]]

    alert_result: Optional[Dict[str, Any]]

    report_result: Optional[Dict[str, Any]]

    mail_analysis_result: Optional[Dict[str, Any]]

    workflow_status: str
    
    evidence_result: Optional[Dict[str, Any]]
