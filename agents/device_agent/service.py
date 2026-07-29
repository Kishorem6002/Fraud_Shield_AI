import json

from langchain_core.messages import HumanMessage
from langchain_core.messages import SystemMessage

from services.llm_service import llm

from agents.device_agent.models import DeviceResult
from agents.device_agent.prompt import SYSTEM_PROMPT


class DeviceService:

    def __init__(self):

        self.llm = llm.with_structured_output(DeviceResult)

    def analyze(self, device: dict) -> DeviceResult:

        messages = [

            SystemMessage(content=SYSTEM_PROMPT),

            HumanMessage(
                content=f"""
Analyze the following device.

Device Information:

{json.dumps(device, indent=4)}

Return the response using the required JSON schema.
"""
            )
        ]

        return self.llm.invoke(messages)