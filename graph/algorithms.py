"""
Graph Algorithms

Enterprise graph analytics for fraud detection.

Responsibilities
----------------
1. Analyze graph context
2. Calculate fraud indicators
3. Produce graph metrics

No database access.
No LLM calls.
"""

from collections import deque


class GraphAlgorithms:

    def __init__(self):
        pass

    # -----------------------------------------------------

    def analyze(self, context: dict) -> dict:
        """
        Main entry point.
        """

        metrics = {

            "shared_device": len(context["shared_devices"]) > 0,

            "shared_ip": len(context["shared_ips"]) > 0,

            "common_neighbor_count":
                len(context["common_neighbors"]),

            "sender_degree":
                len(context["sender_neighbors"]),

            "receiver_degree":
                len(context["receiver_neighbors"]),

            "path_exists":
                self.path_exists(context),

            "risk_score":
                self.calculate_risk(context)

        }

        return metrics

    # -----------------------------------------------------

    def calculate_risk(self, context):

        score = 0

        if context["shared_devices"]:
            score += 35

        if context["shared_ips"]:
            score += 25

        score += len(context["common_neighbors"]) * 5

        if score > 100:
            score = 100

        return score

    # -----------------------------------------------------

    def path_exists(self, context):

        sender = context["sender"]
        receiver = context["receiver"]

        visited = set()

        queue = deque([sender])

        while queue:

            node = queue.popleft()

            if node == receiver:
                return True

            if node in visited:
                continue

            visited.add(node)

            for neighbor in context["sender_neighbors"]:

                if neighbor.id not in visited:
                    queue.append(neighbor.id)

        return False

    # -----------------------------------------------------

    def shortest_path(
        self,
        repository,
        source,
        target
    ):

        visited = set()

        queue = deque([(source, [source])])

        while queue:

            node, path = queue.popleft()

            if node == target:
                return path

            if node in visited:
                continue

            visited.add(node)

            for neighbor in repository.get_neighbors(node):

                if neighbor.id not in visited:

                    queue.append(
                        (
                            neighbor.id,
                            path + [neighbor.id]
                        )
                    )

        return []

    # -----------------------------------------------------

    def degree_centrality(
        self,
        repository,
        node_id
    ):

        return len(
            repository.get_neighbors(node_id)
        )

    # -----------------------------------------------------

    def has_cycle(
        self,
        repository,
        start_node
    ):

        visited = set()

        stack = [(start_node, None)]

        while stack:

            node, parent = stack.pop()

            if node in visited:
                return True

            visited.add(node)

            for neighbor in repository.get_neighbors(node):

                if neighbor.id != parent:

                    stack.append(
                        (neighbor.id, node)
                    )

        return False