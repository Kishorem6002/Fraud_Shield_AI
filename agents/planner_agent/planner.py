import json

from services.groq_llm_service import GroqLLMService
from agents.planner_agent.models import ExecutionPlan
from agents.planner_agent.prompt import SYSTEM_PROMPT


class Planner:

    def __init__(self):
        self.llm = GroqLLMService()

    def create_plan(self, state: dict) -> ExecutionPlan:

        if not state:
            raise ValueError("Workflow state cannot be empty.")

        # The mail agent owns raw Gmail content.  Planner decisions only need
        # its compact investigation summary, not message bodies or subjects.
        planner_state = dict(state)
        mail_result = planner_state.get("mail_analysis_result")
        if isinstance(mail_result, dict):
            planner_state["mail_analysis_result"] = {
                key: value
                for key, value in mail_result.items()
                if key != "suspicious_email_details"
            }

        prompt = f"""{SYSTEM_PROMPT}

Analyze the following workflow state and generate an execution plan.

Workflow State:

{json.dumps(planner_state, indent=4)}

Instructions:

- Decide which specialist agents should execute.
- Return ONLY the execution plan.
- Follow the required JSON schema.
"""

        plan = ExecutionPlan.model_validate_json(self.llm.invoke(prompt))

        return self._normalize_replanning_plan(
            self._include_applicable_graph_analysis(plan, state), state
        )

    @staticmethod
    def _normalize_replanning_plan(plan: ExecutionPlan, state: dict) -> ExecutionPlan:
        """Enforce the investigation phases even when an LLM omits one."""
        has_risk = bool(state.get("risk_result"))
        has_mail = bool(state.get("mail_analysis_result"))

        if not has_risk:
            execute = [name for name in plan.execute if name not in {
                "mail_analysis_agent", "alert_agent", "workflow_executor"
            }]
            if "risk_agent" not in execute:
                execute.append("risk_agent")
            return plan.model_copy(update={
                "execute": execute,
                "next_agent": execute[0] if execute else "risk_agent",
                "investigation_complete": False,
            })

        if has_mail:
            execute = ["alert_agent", "workflow_executor"]
            return plan.model_copy(update={
                "execute": execute,
                "next_agent": "alert_agent",
                "investigation_complete": True,
            })

        if "mail_analysis_agent" in plan.execute:
            return plan.model_copy(update={
                "execute": ["mail_analysis_agent", "risk_agent"],
                "next_agent": "mail_analysis_agent",
                "investigation_complete": False,
                "mail_time_window_hours": plan.mail_time_window_hours or 24,
            })

        return plan.model_copy(update={
            "execute": ["alert_agent", "workflow_executor"],
            "next_agent": "alert_agent",
            "investigation_complete": True,
        })

    @staticmethod
    def _include_applicable_graph_analysis(
        plan: ExecutionPlan,
        state: dict,
    ) -> ExecutionPlan:
        """Keep the plan aligned with GraphAgent's required graph endpoints."""
        payment = state.get("payment")
        graph_is_applicable = (
            isinstance(payment, dict)
            and bool(payment.get("sender"))
            and bool(payment.get("receiver"))
        )

        if not graph_is_applicable or "graph_agent" in plan.execute:
            return plan

        execute = list(plan.execute)
        risk_index = (
            execute.index("risk_agent")
            if "risk_agent" in execute
            else len(execute)
        )
        execute.insert(risk_index, "graph_agent")

        return plan.model_copy(
            update={
                "execute": execute,
                "skip": [name for name in plan.skip if name != "graph_agent"],
            }
        )
