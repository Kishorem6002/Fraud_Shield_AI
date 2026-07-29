"""
Graph State
"""

from typing import Dict, List

from graph.nodes import (
    GraphNode,
    GraphRelationship
)


class GraphState:

    def __init__(self):

        self.nodes: Dict[str, GraphNode] = {}

        self.relationships: List[GraphRelationship] = []

    # =====================================================

    def add_node(self, node: GraphNode):

        self.nodes[node.id] = node

    # =====================================================

    def add_relationship(self, relationship: GraphRelationship):

        self.relationships.append(relationship)

    # =====================================================

    def clear(self):

        self.nodes.clear()

        self.relationships.clear()