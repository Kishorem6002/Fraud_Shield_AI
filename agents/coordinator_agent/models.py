"""
Coordinator Agent Models

Defines:
1. PaymentRequest
2. CoordinatorResponse
"""

from pydantic import BaseModel, Field
from typing import Optional


class PaymentRequest(BaseModel):
    """
    Incoming payment request.
    """

    sender: str = Field(..., description="Sender UPI ID")
    receiver: str = Field(..., description="Receiver UPI ID")
    amount: float = Field(..., gt=0, description="Transaction Amount")
    transaction_time: Optional[str] = None


class CoordinatorResponse(BaseModel):
    """
    Coordinator execution status.
    """

    status: str
    message: str