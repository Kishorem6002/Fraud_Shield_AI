import json
from uuid import uuid4

from services.gemini_llm_service import GeminiLLMService
from .email_formatter import generate_customer_email
import traceback
from .models import AlertAgentOutput
from .prompt import build_prompt
from .state import AlertAgentState
from .validator import AlertWorkflowValidator


class AlertAgent:

    def __init__(self):

        self.name = "Alert Agent"
        self.llm = None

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
            response = (self.llm or GeminiLLMService()).generate(prompt)
            print("\n========== ALERT AGENT INPUT ==========")
            print(json.dumps(input_data, indent=2))
            print("\n========== GEMINI RESPONSE ==========")
            print(json.dumps(response, indent=2))
            print("=====================================")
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
            print("\n========== VALIDATED OUTPUT ==========")
            print(output.model_dump_json(indent=2))
            print("\n========== VALIDATED ALERT OUTPUT ==========")
            print(output.model_dump_json(indent=2))
            print("============================================")
            valid, error = AlertWorkflowValidator.validate(
                output.result.workflow
            )

            if not valid:
                raise ValueError(error)
        except Exception as e:
            traceback.print_exc()
            state["alert_result"] = {
                "agent": "alert_agent",
                "status": "FAILED",
                "error":str(e),
            }
            return state

        agent_state.output = output
        agent_state.validated = True

        # ---------------------------------------------
        # Save Result
        # ---------------------------------------------
        state["alert_result"] = output.model_dump()

        workflow_steps = output.result.workflow
        print("\n========== STORED ALERT RESULT ==========")
        print(f"  Incident ID : {output.result.incident_id}")
        print(f"  Priority    : {output.result.priority}")
        print(f"  Steps       : {len(workflow_steps)}")
        for step in workflow_steps:
            print(f"    Step {step.step}: {step.action} ({step.service})")
        print("=========================================")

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
