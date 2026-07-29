from pydantic import BaseModel
from typing import List, Optional


class ExecutionPlan(BaseModel):

    goal: str

    execute: List[str]

    skip: List[str]

    reason: str

    # ``next_agent`` describes the investigator's immediate next step.  The
    # coordinator still executes the complete ``execute`` list; it does not
    # make this decision itself.
    next_agent: Optional[str] = None

    # False returns control to the planner after the coordinator completes
    # this phase.  True ends the LangGraph workflow.
    investigation_complete: bool = False

    # Reserved for a future wider email investigation.  The mail agent keeps
    # a 24-hour default when this is omitted.
    mail_time_window_hours: Optional[int] = None
