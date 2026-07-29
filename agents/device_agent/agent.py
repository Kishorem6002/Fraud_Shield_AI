from agents.base_agent import BaseAgent

from agents.device_agent.service import DeviceService


class DeviceAgent(BaseAgent):

    def __init__(self):

        super().__init__("Device Agent")

        self.service = DeviceService()

    def run(self, state):

        device = state.get("device", {})

        return self.service.analyze(device)

    def update_state(self, state, result):

        state["device_result"] = result.model_dump()

        state["workflow_status"] = "DEVICE_COMPLETED"

        return state
