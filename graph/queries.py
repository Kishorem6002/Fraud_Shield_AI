"""
Graph Queries

Builds reusable graph queries for fraud analysis.

Responsibilities
----------------
1. Retrieve sender & receiver information
2. Find shared devices
3. Find shared IPs
4. Find direct relationships
5. Build graph context

No graph algorithms.
"""

from typing import Dict, List


class GraphQueries:

    def __init__(self, repository):

        self.repository = repository

    # -----------------------------------------------------

    def build_context(
        self,
        sender: str,
        receiver: str
    ) -> Dict:

        """
        Build the complete graph context
        used by GraphService.
        """

        context = {

            "sender": sender,

            "receiver": receiver,

            "sender_node": self.repository.get_node(sender),

            "receiver_node": self.repository.get_node(receiver),

            "sender_neighbors": self.repository.get_neighbors(sender),

            "receiver_neighbors": self.repository.get_neighbors(receiver),

            "shared_devices": self.find_shared_devices(
                sender,
                receiver
            ),

            "shared_ips": self.find_shared_ips(
                sender,
                receiver
            ),

            "common_neighbors": self.find_common_neighbors(
                sender,
                receiver
            ),

            "relationships": self.repository.get_relationships()

        }

        return context

    # -----------------------------------------------------

    def find_shared_devices(
        self,
        sender: str,
        receiver: str
    ) -> List:

        sender_devices = self._devices(sender)

        receiver_devices = self._devices(receiver)

        return list(
            set(sender_devices).intersection(receiver_devices)
        )

    # -----------------------------------------------------

    def find_shared_ips(
        self,
        sender: str,
        receiver: str
    ) -> List:

        sender_ips = self._ips(sender)

        receiver_ips = self._ips(receiver)

        return list(
            set(sender_ips).intersection(receiver_ips)
        )

    # -----------------------------------------------------

    def find_common_neighbors(
        self,
        sender: str,
        receiver: str
    ) -> List:

        sender_neighbors = {

            node.id
            for node in self.repository.get_neighbors(sender)
        }

        receiver_neighbors = {

            node.id
            for node in self.repository.get_neighbors(receiver)
        }

        return list(
            sender_neighbors.intersection(
                receiver_neighbors
            )
        )

    # -----------------------------------------------------

    def _devices(
        self,
        account: str
    ) -> List:

        devices = []

        relationships = self.repository.get_relationships_of(
            account
        )

        for relation in relationships:

            if relation.relation == "USES_DEVICE":

                devices.append(relation.target)

        return devices

    # -----------------------------------------------------

    def _ips(
        self,
        account: str
    ) -> List:

        ips = []

        relationships = self.repository.get_relationships_of(
            account
        )

        for relation in relationships:

            if relation.relation == "USES_IP":

                ips.append(relation.target)

        return ips