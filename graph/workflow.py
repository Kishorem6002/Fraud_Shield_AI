"""
LangGraph Workflow

Creates and compiles the FraudShield AI workflow.
"""

from langgraph.graph import StateGraph, START, END

from agents.state import FraudState

from agents.coordinator_agent.agent import CoordinatorAgent
from agents.planner_agent.agent import PlannerAgent


def build_workflow():

    # Create workflow
    workflow = StateGraph(FraudState)

    # Create agents
    coordinator = CoordinatorAgent()
    planner = PlannerAgent()
    
    # Register nodes
    workflow.add_node("Coordinator", coordinator.execute)
    workflow.add_node("Planner", planner.execute)

    # Workflow
    workflow.add_edge(START, "Planner")
    workflow.add_edge("Planner", "Coordinator")
    workflow.add_conditional_edges(
        "Coordinator",
        lambda state: (
            END
            if state.get("execution_plan", {}).get("investigation_complete")
            else "Planner"
        ),
        {"Planner": "Planner", END: END},
    )

    # Compile
    return workflow.compile()
