"""
Planner Agent

Responsible for:
- Calling the Planner (LLM)
- Storing the execution plan in the workflow state
"""

from agents.state import FraudState
from agents.planner_agent.planner import Planner


class PlannerAgent:

    def __init__(self):
        self.name = "Planner Agent"
        self.planner = Planner()

    def execute(self, state: FraudState) -> FraudState:
        """
        Generate an execution plan and update the workflow state.
        """

        print("\n" + "=" * 60)
        print(f"🚀 {self.name}")
        print("=" * 60)

        # Generate execution plan
        plan = self.planner.create_plan(state)

        # Save the plan into the state
        state["execution_plan"] = plan.model_dump()

        # Update workflow status
        state["workflow_status"] = "PLAN_CREATED"

        print("\nExecution Plan")
        print(plan.model_dump_json(indent=4))

        print(f"\n✅ {self.name} Completed")

        return state