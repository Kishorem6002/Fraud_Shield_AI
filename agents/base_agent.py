from abc import ABC, abstractmethod

from agents.state import FraudState


class BaseAgent(ABC):

    def __init__(self, name: str):
        self.name = name

    def execute(self, state: FraudState) -> FraudState:

        self.log_start()

        result = self.run(state)

        state = self.update_state(state, result)

        self.log_end()

        return state

    @abstractmethod
    def run(self, state: FraudState):
        """
        Agent-specific business logic.
        """
        pass

    @abstractmethod
    def update_state(self, state: FraudState, result):
        """
        Save results back into the workflow state.
        """
        pass

    def log_start(self):

        print("\n" + "=" * 60)
        print(f"🚀 {self.name}")
        print("=" * 60)

    def log_end(self):

        print(f"✅ {self.name} Completed")