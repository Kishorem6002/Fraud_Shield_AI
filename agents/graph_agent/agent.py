from agents.graph_agent.service import GraphService


class GraphAgent:

    def __init__(self):
        self.service = None

    def execute(self, state):
        payment = state["payment"]

        service = self.service or GraphService()
        result = service.analyze(
            sender=payment["sender"],
            receiver=payment["receiver"]
        )

        state["graph_result"] = result
        return state
