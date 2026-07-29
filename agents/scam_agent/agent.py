import re

from agents.state import FraudState
from services.gemini_llm_service import GeminiLLMService
from services.speech_to_text_service import SpeechToTextService

from .models import (
    ScamAgentInput,
    ScamAgentOutput,
    ScamAnalysis,
)
from .prompt import (
    ANALYZE_PROMPT,
    GOAL_PROMPT,
    VALID_SCAM_TYPES,
)
from .state import ScamAgentState


class ScamAgent:
    """
    AI Agent responsible for detecting digital payment scams.
    """

    def __init__(self):
        self.llm = GeminiLLMService()

    def goal(self, state: ScamAgentState):
        state.goal = GOAL_PROMPT
        return state

    def analyze(self, state: ScamAgentState):
        communication = f"""
Call Transcript:
{state.input_data.call_transcript or ""}

SMS:
{state.input_data.sms or ""}

Email:
{state.input_data.email or ""}

WhatsApp:
{state.input_data.whatsapp_chat or ""}
"""

        try:
            prompt = ANALYZE_PROMPT + "\n\n" + communication
            response = self.llm.generate(prompt)
            if response.get("status") == "ERROR":
                raise ValueError(response.get("message", "Gemini request failed."))
            state.analysis = ScamAnalysis.model_validate(response)
        except Exception as e:
            state.error = (
                f"Failed to parse LLM response.\n\n"
                f"{e}"
            )

        return state

    def execute_task(self, state: ScamAgentState):
        analysis = state.analysis

        risk = int(analysis.confidence * 100)
        risk = max(0, min(100, risk))

        state.output = ScamAgentOutput(
            status="SUCCESS",
            risk=risk,
            fraud_type=analysis.fraud_type,
            confidence=analysis.confidence,
            reason=analysis.detected_patterns,
            data={
                "explanation": analysis.explanation
            }
        )

        return state

    def validate(self, state: ScamAgentState):
        if state.output.fraud_type not in VALID_SCAM_TYPES:
            state.output.fraud_type = "Unknown"

        state.output.confidence = max(
            0.0,
            min(1.0, state.output.confidence)
        )

        state.output.risk = max(
            0,
            min(100, state.output.risk)
        )

        state.validated = True
        return state

    # =====================================================
    # Coordinator Entry Point
    # =====================================================
    def execute(self, state: FraudState):
        print("=" * 60)
        print("Scam Agent Started")
        print("=" * 60)

        # Transcribe audio file if provided
        audio_file = state.get("audio_file") or state.get("payment", {}).get("audio_file")
        if audio_file:
            transcript = SpeechToTextService().transcribe(audio_file)
            state["message"] = transcript

        payment = state.get("payment", {})

        # Get the generic message from FraudState
        message = state.get("message", "")

        # Build input for the Scam Agent
        input_data = ScamAgentInput(
            call_transcript=payment.get("call_transcript"),
            sms=payment.get("sms") or message,
            email=payment.get("email"),
            whatsapp_chat=payment.get("whatsapp_chat")
        )

        print("\nScamAgent Input")
        print(input_data.model_dump())

        scam_state = ScamAgentState(
            input_data=input_data
        )

        scam_state = self.goal(scam_state)

        if scam_state.error:
            print(scam_state.error)
            return state

        scam_state = self.analyze(scam_state)

        if scam_state.error:
            print(scam_state.error)
            state["scam_result"] = {
                "agent": "scam_agent",
                "status": "FAILED",
                "error": scam_state.error,
            }
            return state

        scam_state = self.execute_task(scam_state)

        if scam_state.error:
            print(scam_state.error)
            return state

        scam_state = self.validate(scam_state)

        state["scam_result"] = scam_state.output.model_dump()

        print("\nScam Result")
        print(state["scam_result"])

        print("=" * 60)
        print("Scam Agent Completed")
        print("=" * 60)

        return state

    @staticmethod
    def _extract_json(response: str) -> str:
        cleaned = response.strip()

        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()

        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not match:
            raise ValueError("Scam Agent response did not contain a JSON object.")

        return match.group(0)
