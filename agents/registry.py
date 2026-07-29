from agents.transaction_agent.agent import TransactionAgent
from agents.device_agent.agent import DeviceAgent
from agents.graph_agent.agent import GraphAgent
from agents.scam_agent.agent import ScamAgent
from agents.risk_agent.agent import RiskAgent
from agents.alert_agent import AlertAgent
from services.workflow_executor import WorkflowExecutor
from agents.evidence_agent.agent import EvidenceAgent
from agents.mail_analysis_agents import MailAnalysisAgent
AGENT_REGISTRY = {
    "transaction_agent": TransactionAgent(),
    "device_agent": DeviceAgent(),
    "graph_agent": GraphAgent(),
    "scam_agent": ScamAgent(),
    "risk_agent": RiskAgent(),
    "alert_agent":AlertAgent(),
    "workflow_executor": WorkflowExecutor(),
    "evidence_agent": EvidenceAgent(),
    "mail_analysis_agent":MailAnalysisAgent(),

}