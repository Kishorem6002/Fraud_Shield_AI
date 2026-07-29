import json
from uuid import uuid4

from services.gemini_llm_service import GeminiLLMService
from .email_formatter import generate_customer_email

from .models import AlertAgentOutput
from .prompt import build_prompt
from .state import AlertAgentState
from .validator import AlertWorkflowValidator


class AlertAgent:

    def __init__(self):

        self.name = "Alert Agent"
        self.llm = GeminiLLMService()

    def execute(self, state: dict):

        print("\n" + "=" * 60)
        print(f"🚨 {self.name}")
        print("=" * 60)

        # ---------------------------------------------
        # Build Input
        # ---------------------------------------------
        input_data = {
            "transaction_result": state.get("transaction_result"),
            "device_result": state.get("device_result"),
            "graph_result": state.get("graph_result"),
            "scam_result": state.get("scam_result"),
            "risk_result": state.get("risk_result")
        }

        agent_state = AlertAgentState(input_data=input_data)

        agent_state.goal = (
            "Generate an autonomous incident response workflow."
        )

        # ---------------------------------------------
        # Build Prompt
        # ---------------------------------------------
        prompt = build_prompt(input_data)
        agent_state.analysis = prompt

        # ---------------------------------------------
        # LLM
        # ---------------------------------------------
        print("\nGenerating Incident Response Workflow...\n")

        try:
            response = self.llm.generate(prompt)
            if response.get("status") == "ERROR":
                raise ValueError(response.get("message", "Gemini request failed."))
            data = response

        except Exception as e:
            state["alert_result"] = {
                "agent": "alert_agent",
                "status": "FAILED",
                "error": f"Invalid LLM response: {e}",
            }
            return state

        # ---------------------------------------------
        # Incident ID
        # ---------------------------------------------
        if "result" in data:
            data["result"]["incident_id"] = (
                "INC-" + uuid4().hex[:8].upper()
            )

        # ---------------------------------------------
        # Validate Output
        # ---------------------------------------------
        try:
            output = AlertAgentOutput.model_validate(data)

            valid, error = AlertWorkflowValidator.validate(
                output.result.workflow
            )

            if not valid:
                raise ValueError(error)
        except Exception as e:
            state["alert_result"] = {
                "agent": "alert_agent",
                "status": "FAILED",
                "error": f"Invalid Alert Agent output: {e}",
            }
            return state

        agent_state.output = output
        agent_state.validated = True

        # ---------------------------------------------
        # Save Result
        # ---------------------------------------------
        state["alert_result"] = output.model_dump()


        return state

    @staticmethod
    def _parse_json_response(response: str) -> dict:
        cleaned = response.strip()

        if cleaned.startswith("```"):
            first_newline = cleaned.find("\n")
            if first_newline == -1 or not cleaned.endswith("```"):
                raise ValueError("Malformed Markdown code fence.")
            cleaned = cleaned[first_newline + 1:-3].strip()

        data = json.loads(cleaned)
        if not isinstance(data, dict):
            raise ValueError("Alert Agent response must be a JSON object.")

        return data
