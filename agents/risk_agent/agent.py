import json
import re

from agents.state import FraudState

from services.groq_llm_service import GroqLLMService

from .models import (
    RiskAgentInput,
    RiskAgentOutput,
    RiskAnalysis
)

from .state import RiskAgentState

from .prompt import (
    GOAL_PROMPT,
    ANALYZE_PROMPT
)


class RiskAgent:

    def __init__(self):

        self.llm = None

    # =====================================================
    # Execute
    # =====================================================

    def execute(self, state: FraudState) -> FraudState:

        transaction_result = state.get("transaction_result", {})
        device_result = state.get("device_result", {})
        graph_result = state.get("graph_result", {})
        scam_result = state.get("scam_result", {})
        mail_result = state.get("mail_analysis_result", {})

        # Risk assessment needs the mail evidence conclusion, not individual
        # message content.  Detailed records remain available in shared state
        # for a specialist that explicitly needs them.
        mail_summary = dict(mail_result) if isinstance(mail_result, dict) else {}
        mail_summary.pop("suspicious_email_details", None)

        input_data = RiskAgentInput(
            transaction_result=transaction_result,
            device_result=device_result,
            graph_result=graph_result,
            scam_result=scam_result,
            mail_analysis_result=mail_summary,
        )

        agent_state = RiskAgentState(
            input_data=input_data,
            goal=GOAL_PROMPT,
        )

        try:

            prompt = self.build_prompt(agent_state)

            response = (self.llm or GroqLLMService()).invoke(prompt)

            analysis = RiskAnalysis.model_validate(
                self._parse_json_response(response)
            )

            output = RiskAgentOutput(
                status="SUCCESS",
                overall_risk=analysis.overall_risk,
                risk_level=analysis.risk_level,
                decision=analysis.decision,
                confidence=analysis.confidence,
                reason=analysis.reason,
                recommendation=analysis.recommendation,
            )

            agent_state.analysis = analysis
            agent_state.output = output
            agent_state.validated = True

            state["risk_result"] = output.model_dump()

        except Exception as e:

            agent_state.error = str(e)

            state["risk_result"] = {
                "agent": "risk_agent",
                "status": "FAILED",
                "error": str(e)
            }

        return state

    @staticmethod
    def _parse_json_response(response: str) -> dict:
        cleaned = response.strip()

        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()

        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not match:
            raise ValueError("Risk Agent response did not contain a JSON object.")

        return json.loads(match.group(0))

    # =====================================================
    # Prompt Builder
    # =====================================================

    def build_prompt(self, agent_state: RiskAgentState):

        return f"""
{ANALYZE_PROMPT}

Transaction Result
{json.dumps(agent_state.input_data.transaction_result, indent=4)}

Device Result
{json.dumps(agent_state.input_data.device_result, indent=4)}

Graph Result
{json.dumps(agent_state.input_data.graph_result, indent=4)}

Scam Result
{json.dumps(agent_state.input_data.scam_result, indent=4)}

Mail Analysis Result
{json.dumps(agent_state.input_data.mail_analysis_result, indent=4)}
"""
