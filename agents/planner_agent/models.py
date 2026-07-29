from pydantic import BaseModel
from typing import List


class ExecutionPlan(BaseModel):

    goal: str

    execute: List[str]

    skip: List[str]

    reason: str