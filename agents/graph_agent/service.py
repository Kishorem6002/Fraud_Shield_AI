"""
Graph Agent Service

Coordinates graph retrieval, graph analytics,
and LLM reasoning.
"""

from graph.repository import GraphRepository
from graph.queries import GraphQueries
from graph.algorithms import GraphAlgorithms

from services.groq_llm_service import GroqLLMService

from agents.graph_agent.prompt import GRAPH_PROMPT
from agents.graph_agent.models import GraphResult


class GraphService:

    def __init__(self):

        self.repository = GraphRepository()
        self.queries = GraphQueries(self.repository)
        self.algorithms = GraphAlgorithms()
        self.llm = GroqLLMService()

    def analyze(self, sender: str, receiver: str) -> dict:

        print("\nCollecting graph information...")

        graph_context = self.queries.build_context(
            sender=sender,
            receiver=receiver
        )

        print("Running graph algorithms...")

        analytics = self.algorithms.analyze(graph_context)

        prompt = GRAPH_PROMPT.format(

            sender=sender,
            receiver=receiver,

            shared_device=analytics["shared_device"],
            shared_ip=analytics["shared_ip"],
            common_neighbor_count=analytics["common_neighbor_count"],

            sender_degree=analytics["sender_degree"],
            receiver_degree=analytics["receiver_degree"],

            path_exists=analytics["path_exists"],

            risk_score=analytics["risk_score"]

        )

        print("\nGraph Prompt Ready")
        print(prompt)

        result = GraphResult.model_validate_json(self.llm.invoke(prompt))
        return result.model_dump()
