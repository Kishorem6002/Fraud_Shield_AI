"""
Planner Agent

Responsible for:
- Calling the Planner (LLM)
- Storing the execution plan in the workflow state
"""

from agents.state import FraudState
from agents.planner_agent.planner import Planner


class PlannerAgent:

    def __init__(self, planner: Planner | None = None):
        self.name = "Planner Agent"
        self.planner = planner or Planner()

    def execute(self, state: FraudState) -> FraudState:
        """
        Generate an execution plan and update the workflow state.
        """

        print("\n" + "=" * 60)
        print(f"[Planner] {self.name}")
        print("=" * 60)

        plan = self.planner.create_plan(state)

        plan_dict = plan.model_dump()

        execute = plan_dict.get("execute", [])

        if not execute:
            raise ValueError("Planner generated an empty execution plan.")

        state["execution_plan"] = plan_dict
        state["workflow_status"] = "PLAN_CREATED"

        print("\nExecution Plan")
        print(plan.model_dump_json(indent=4))

        return state
