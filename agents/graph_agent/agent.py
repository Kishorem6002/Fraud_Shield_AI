from agents.graph_agent.service import GraphService


class GraphAgent:

    def __init__(self):
        self.service = GraphService()

    def execute(self, state):
        payment = state["payment"]

        result = self.service.analyze(
            sender=payment["sender"],
            receiver=payment["receiver"]
        )

        state["graph_result"] = result
        return state