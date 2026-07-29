"""
Graph Node Models

Defines all graph entities used by the fraud detection engine.
"""

from enum import Enum
from typing import Dict, Any
from pydantic import BaseModel, Field


# ==========================================================
# Node Types
# ==========================================================

class NodeType(str, Enum):

    ACCOUNT = "ACCOUNT"

    DEVICE = "DEVICE"

    IP = "IP"

    MERCHANT = "MERCHANT"

    TRANSACTION = "TRANSACTION"

    EMAIL = "EMAIL"

    PHONE = "PHONE"


# ==========================================================
# Relationship Types
# ==========================================================

class RelationshipType(str, Enum):

    TRANSFERRED_TO = "TRANSFERRED_TO"

    USES_DEVICE = "USES_DEVICE"

    USES_IP = "USES_IP"

    PAID_TO = "PAID_TO"

    HAS_EMAIL = "HAS_EMAIL"

    HAS_PHONE = "HAS_PHONE"

    OWNS_ACCOUNT = "OWNS_ACCOUNT"


# ==========================================================
# Graph Node
# ==========================================================

class GraphNode(BaseModel):

    id: str

    label: NodeType

    properties: Dict[str, Any] = Field(default_factory=dict)


# ==========================================================
# Graph Relationship
# ==========================================================

class GraphRelationship(BaseModel):

    source: str

    target: str

    relation: RelationshipType

    properties: Dict[str, Any] = Field(default_factory=dict)