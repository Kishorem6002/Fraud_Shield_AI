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

        prompt = f"""{SYSTEM_PROMPT}

Analyze the following workflow state and generate an execution plan.

Workflow State:

{json.dumps(state, indent=4)}

Instructions:

- Decide which specialist agents should execute.
- Return ONLY the execution plan.
- Follow the required JSON schema.
"""

        plan = ExecutionPlan.model_validate_json(self.llm.invoke(prompt))

        return self._include_applicable_graph_analysis(plan, state)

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
