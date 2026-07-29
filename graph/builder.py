"""
Graph Builder

Converts incoming payment data into graph nodes and relationships.
"""

from graph.nodes import (
    GraphNode,
    GraphRelationship,
    NodeType,
    RelationshipType
)

from graph.repository import GraphRepository


class GraphBuilder:

    def __init__(self):

        self.repository = GraphRepository()

    # ======================================================

    def build(self, payment: dict):

        """
        Build graph from a payment transaction.
        """

        sender = payment.get("sender")
        receiver = payment.get("receiver")
        device = payment.get("device_id")
        ip = payment.get("ip")
        merchant = payment.get("merchant")

        # ------------------------------------------
        # Create Nodes
        # ------------------------------------------

        if sender:
            self._create_account(sender)

        if receiver:
            self._create_account(receiver)

        if device:
            self._create_device(device)

        if ip:
            self._create_ip(ip)

        if merchant:
            self._create_merchant(merchant)

        # ------------------------------------------
        # Create Relationships
        # ------------------------------------------

        if sender and receiver:

            self._create_relationship(

                sender,

                receiver,

                RelationshipType.TRANSFERRED_TO

            )

        if sender and device:

            self._create_relationship(

                sender,

                device,

                RelationshipType.USES_DEVICE

            )

        if sender and ip:

            self._create_relationship(

                sender,

                ip,

                RelationshipType.USES_IP

            )

        if sender and merchant:

            self._create_relationship(

                sender,

                merchant,

                RelationshipType.PAID_TO

            )

    # ======================================================

    def _create_account(self, account):

        if self.repository.node_exists(account):
            return

        node = GraphNode(

            id=account,

            label=NodeType.ACCOUNT,

            properties={}

        )

        self.repository.graph.add_node(node)

    # ======================================================

    def _create_device(self, device):

        if self.repository.node_exists(device):
            return

        node = GraphNode(

            id=device,

            label=NodeType.DEVICE,

            properties={}

        )

        self.repository.graph.add_node(node)

    # ======================================================

    def _create_ip(self, ip):

        if self.repository.node_exists(ip):
            return

        node = GraphNode(

            id=ip,

            label=NodeType.IP,

            properties={}

        )

        self.repository.graph.add_node(node)

    # ======================================================

    def _create_merchant(self, merchant):

        if self.repository.node_exists(merchant):
            return

        node = GraphNode(

            id=merchant,

            label=NodeType.MERCHANT,

            properties={}

        )

        self.repository.graph.add_node(node)

    # ======================================================

    def _create_relationship(

        self,

        source,

        target,

        relation

    ):

        if self.repository.relationship_exists(

            source,

            target,

            relation

        ):
            return

        edge = GraphRelationship(

            source=source,

            target=target,

            relation=relation,

            properties={}

        )

        self.repository.graph.add_relationship(edge)