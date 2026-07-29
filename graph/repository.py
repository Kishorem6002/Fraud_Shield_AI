"""
Graph Repository

Provides CRUD operations on the shared graph database.
"""

from typing import List

from graph.nodes import (
    GraphNode,
    GraphRelationship
)

from graph.storage import graph_db


class GraphRepository:

    def __init__(self):

        # Shared singleton graph
        self.graph = graph_db

    # =====================================================

    def load_graph(self):
        return self.graph

    # =====================================================

    def get_node(self, node_id):

        return self.graph.nodes.get(node_id)

    # =====================================================

    def get_all_nodes(self):

        return list(self.graph.nodes.values())

    # =====================================================

    def get_relationships(self):

        return self.graph.relationships

    # =====================================================

    def get_neighbors(self, node_id):

        neighbors = []

        for edge in self.graph.relationships:

            if edge.source == node_id:

                neighbor = self.get_node(edge.target)

                if neighbor:

                    neighbors.append(neighbor)

        return neighbors

    # =====================================================

    def get_relationships_of(self, node_id):

        edges = []

        for edge in self.graph.relationships:

            if edge.source == node_id or edge.target == node_id:

                edges.append(edge)

        return edges

    # =====================================================

    def node_exists(self, node_id):

        return node_id in self.graph.nodes

    # =====================================================

    def relationship_exists(

        self,

        source,

        target,

        relation

    ):

        for edge in self.graph.relationships:

            if (

                edge.source == source

                and edge.target == target

                and edge.relation == relation

            ):

                return True

        return False

    # =====================================================

    def clear(self):

        self.graph.nodes.clear()
        self.graph.relationships.clear()