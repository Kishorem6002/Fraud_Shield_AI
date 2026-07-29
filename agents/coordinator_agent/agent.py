"""Dependency-driven orchestration for the FraudShield AI execution plan."""

import asyncio
from dataclasses import dataclass
from typing import Optional
import traceback
from agents.registry import AGENT_REGISTRY


@dataclass(frozen=True)
class AgentDefinition:
    """Scheduling metadata for one registered agent.

    Dependencies represent completion barriers, rather than successful output,
    so a failed specialist does not prevent the rest of an investigation from
    producing its best available result.
    """

    dependencies: frozenset[str] = frozenset()
    parallelizable: bool = False
    result_key: Optional[str] = None


# This is the scheduling configuration. Adding an independent specialist only
# requires an entry here (and an AGENT_REGISTRY entry), not coordinator logic.
# ``analysis_phase`` is a virtual barrier satisfied after every planned
# parallelizable analysis agent has completed.
AGENT_DEFINITIONS = {
    "transaction_agent": AgentDefinition(
        parallelizable=True, result_key="transaction_result"
    ),
    "device_agent": AgentDefinition(
        parallelizable=True, result_key="device_result"
    ),
    "graph_agent": AgentDefinition(
        parallelizable=True, result_key="graph_result"
    ),
    "scam_agent": AgentDefinition(
        parallelizable=True, result_key="scam_result"
    ),
    "mail_analysis_agent": AgentDefinition(
        parallelizable=True, result_key="mail_analysis_result"
    ),
    "risk_agent": AgentDefinition(
        dependencies=frozenset({"analysis_phase"}), result_key="risk_result"
    ),
    "alert_agent": AgentDefinition(
        dependencies=frozenset({"risk_agent"}), result_key="alert_result"
    ),
    "workflow_executor": AgentDefinition(
        dependencies=frozenset({"alert_agent"}), result_key="workflow_execution"
    ),
    "evidence_agent": AgentDefinition(
        dependencies=frozenset({"workflow_executor"}), result_key="evidence_result"
    ),
    # Reserved downstream stages: their implementations are not present in
    # this repository yet, but their dependency contract is explicit here.
    "intelligence_agent": AgentDefinition(
        dependencies=frozenset({"evidence_agent"})
    ),
    "report_agent": AgentDefinition(
        dependencies=frozenset({"intelligence_agent"})
    ),
}


class CoordinatorAgent:
    """Schedules the planner's agents according to configured dependencies."""

    def __init__(self):
        self.name = "Coordinator Agent"

    def execute(self, state: dict):
        print("\n" + "=" * 60)
        print(f"ðŸš€ {self.name}")
        print("=" * 60)

        state.setdefault("execution_plan", None)
        state.setdefault("transaction_result", None)
        state.setdefault("device_result", None)
        state.setdefault("workflow_status", "START")

        execution_plan = state.get("execution_plan") or {}
        agents_to_execute = execution_plan.get("execute", [])

        if not isinstance(agents_to_execute, list):
            raise ValueError("execution_plan.execute must be a list.")

        print("\nExecution Order:")
        print(agents_to_execute)

        # Agent implementations are synchronous. asyncio.to_thread keeps their
        # interfaces intact while allowing all ready analysis work to overlap.
        failures = asyncio.run(self._execute_plan(state, agents_to_execute))

        state["workflow_status"] = (
            "COMPLETED" if not failures else "COMPLETED_WITH_ERRORS"
        )

        print("\n" + "=" * 60)
        print("âœ… Coordinator Completed")
        print("=" * 60)

        return state

    async def _execute_plan(self, state: dict, agent_names: list[str]) -> list[str]:
        """Run the plan in dependency-ready batches until all entries finish."""
        failures: list[str] = []
        pending = list(dict.fromkeys(agent_names))
        completed: set[str] = set()
        planned_analysis_agents = {
            name
            for name in pending
            if self._definition_for(name).parallelizable
        }

        while pending:
            ready = [
                name
                for name in pending
                if self._dependencies_satisfied(
                    name, completed, planned_analysis_agents, state
                )
            ]

            if not ready:
                # A malformed plan must not stop all other possible work.
                name = pending.pop(0)
                message = f"{name} has unresolved dependencies. Skipping..."
                print(f"\nâš  {message}")
                failures.append(message)
                completed.add(name)
                continue

            parallel_ready = [
                name for name in ready if self._definition_for(name).parallelizable
            ]
            if parallel_ready:
                failures.extend(
                    await self._execute_parallel_batch(state, parallel_ready)
                )
                for name in parallel_ready:
                    pending.remove(name)
                    completed.add(name)
                continue

            # Post-analysis stages are explicitly non-parallelizable. The plan
            # supplies the stable tie-break order if multiple stages are ready.
            name = ready[0]
            error = self._execute_agent(state, name)
            if error is not None:
                failures.append(error)
            pending.remove(name)
            completed.add(name)

        return failures

    def _dependencies_satisfied(
        self,
        agent_name: str,
        completed: set[str],
        planned_analysis_agents: set[str],
        state: dict | None = None,
    ) -> bool:
        dependencies = self._definition_for(agent_name).dependencies

        for dependency in dependencies:
            if dependency == "analysis_phase":
                if not planned_analysis_agents.issubset(completed):
                    return False
            elif dependency not in completed:
                # A dependency produced in a previous Coordinator phase is
                # already present in state via its result_key.  Treat it as
                # satisfied so Phase-2 agents are not incorrectly skipped.
                dep_def = self._definition_for(dependency)
                already_in_state = (
                    state is not None
                    and dep_def.result_key is not None
                    and state.get(dep_def.result_key) is not None
                )
                if not already_in_state:
                    return False

        return True

    async def _execute_parallel_batch(
        self, state: dict, agent_names: list[str]
    ) -> list[str]:
        """Execute all ready independent agents and merge their owned outputs."""
        print("\nâž¡ Executing ready analysis agents in parallel")

        # gather(return_exceptions=True) lets every independent investigation
        # finish even when one provider or agent raises an exception.
        results = await asyncio.gather(
            *(
                asyncio.to_thread(self._execute_analysis_agent, state.copy(), name)
                for name in agent_names
            ),
            return_exceptions=True,
        )

        failures: list[str] = []
        for name, result in zip(agent_names, results):
            if isinstance(result, Exception):
                message = f"{name} failed during parallel execution: {result}"
                print(f"\nâš  {message}")
                failures.append(message)
                continue

            result_key = self._definition_for(name).result_key
            if result_key:
                if result_key not in result:
                    raise ValueError(
                        f"{name} completed but did not return '{result_key}'."
                    )

                state[result_key] = result[result_key]

                print(f"✅ {name} -> {result_key} stored successfully")

        return failures

    def _execute_analysis_agent(self, state: dict, agent_name: str) -> dict:
        """Execute one independent agent against an isolated state snapshot."""
        agent = AGENT_REGISTRY.get(agent_name)
        if agent is None:
            raise ValueError("Agent is not registered.")

        print(f"\nâž¡ Executing {agent_name}")
        return agent.execute(state)

    def _execute_agent(self, state: dict, agent_name: str) -> Optional[str]:
        """Execute one dependent entry without halting the rest of the plan."""
        agent = AGENT_REGISTRY.get(agent_name)
        if agent is None:
            message = f"{agent_name} is not registered. Skipping..."
            print(f"\nâš  {message}")
            return message

        try:
            print(f"\nâž¡ Executing {agent_name}")
            updated_state = agent.execute(state)

            if updated_state is None:
                raise ValueError(
                    f"{agent_name} returned None."
                )

            state.update(updated_state)

            print(f"✅ {agent_name} completed successfully")
        except Exception as error:
            traceback.print_exc()
            message = f"{agent_name} failed: {error}"
            print(f"\n⚠ {message}")

            return message

        return None

    @staticmethod
    def _definition_for(agent_name: str) -> AgentDefinition:
        """Keep unconfigured plan entries backward compatible and sequential."""
        return AGENT_DEFINITIONS.get(agent_name, AgentDefinition())
