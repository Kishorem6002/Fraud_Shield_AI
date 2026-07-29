"""Evidence-bounded communication analysis for fraud investigations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Protocol

from agents.state import FraudState
from services.gemini_llm_service import GeminiLLMService
from services.speech_to_text_service import SpeechToTextService

from .models import EvidenceFinding, EvidenceItem, ScamAgentInput, ScamAgentOutput, ScamAnalysis
from .prompt import ANALYZE_PROMPT, VALID_SCAM_TYPES


class ScamLLM(Protocol):
    def generate(self, prompt: str) -> dict[str, Any]: ...


class ScamAgent:
    """Classifies only evidence that is already present in the shared state."""

    _TEXT_FIELDS = (
        "sms", "whatsapp_chat", "email", "call_transcript", "voice_transcript",
        "ocr_text", "user_complaint", "bank_response", "transaction_description",
        "description", "merchant", "upi_id", "receiver", "receiver_name",
    )

    def __init__(
        self,
        llm: ScamLLM | None = None,
        speech_to_text: SpeechToTextService | None = None,
    ) -> None:
        # Do not require cloud credentials simply to import the agent registry.
        # Provider creation is deferred until a live investigation needs it.
        self.llm = llm
        self.speech_to_text = speech_to_text

    def execute(self, state: FraudState) -> FraudState:
        input_data = self._build_input(state)
        if not input_data.evidence:
            state["scam_result"] = self._insufficient_result().model_dump()
            return state

        try:
            llm = self.llm or GeminiLLMService()
            response = llm.generate(self._build_prompt(input_data))
            if not isinstance(response, Mapping) or response.get("status") == "ERROR":
                raise ValueError(str(response.get("message", "LLM request failed.")) if isinstance(response, Mapping) else "LLM response was not a JSON object.")
            analysis = ScamAnalysis.model_validate(response)
            self._validate_analysis(analysis, input_data.evidence)
            state["scam_result"] = (
                self._insufficient_result().model_dump()
                if not analysis.findings
                else self._to_output(analysis).model_dump()
            )
        except Exception as error:
            state["scam_result"] = ScamAgentOutput(
                status="FAILED", risk=0, fraud_type="Unknown", confidence=0.0,
                reason=[], data={"error": str(error)},
            ).model_dump()
        return state

    def _build_input(self, state: Mapping[str, Any]) -> ScamAgentInput:
        evidence = self._collect_evidence(state)
        audio_path = state.get("audio_file") or self._mapping(state.get("payment")).get("audio_file")
        if audio_path:
            transcript = (self.speech_to_text or SpeechToTextService()).transcribe(str(audio_path))
            if isinstance(transcript, str) and transcript.strip():
                evidence.append(EvidenceItem(id="audio.transcript", source="audio", field="transcript", content=transcript.strip()))
        payment = self._mapping(state.get("payment"))
        return ScamAgentInput(
            evidence=evidence,
            case_context={key: payment[key] for key in ("amount", "currency", "payment_method", "timestamp") if key in payment},
        )

    def _collect_evidence(self, state: Mapping[str, Any]) -> list[EvidenceItem]:
        collected: list[EvidenceItem] = []
        sources = (
            ("payment", self._mapping(state.get("payment"))),
            ("communications", self._mapping(state.get("communications"))),
            ("investigation", state),
        )
        seen: set[tuple[str, str]] = set()
        for source, data in sources:
            for field in self._TEXT_FIELDS:
                value = data.get(field)
                if isinstance(value, str) and value.strip() and (field, value.strip()) not in seen:
                    seen.add((field, value.strip()))
                    collected.append(EvidenceItem(id=f"{source}.{field}", source=source, field=field, content=value.strip()))
        attachments = state.get("attachments")
        if isinstance(attachments, list):
            for index, attachment in enumerate(attachments):
                if isinstance(attachment, Mapping) and isinstance(attachment.get("text"), str) and attachment["text"].strip():
                    collected.append(EvidenceItem(id=f"attachments.{index}.text", source="attachment", field="text", content=attachment["text"].strip()))
        return collected

    @staticmethod
    def _mapping(value: Any) -> Mapping[str, Any]:
        return value if isinstance(value, Mapping) else {}

    @staticmethod
    def _build_prompt(input_data: ScamAgentInput) -> str:
        return f"{ANALYZE_PROMPT}\n\nSupplied investigation evidence:\n{input_data.model_dump_json()}"

    @staticmethod
    def _validate_analysis(analysis: ScamAnalysis, evidence: list[EvidenceItem]) -> None:
        if analysis.fraud_type not in VALID_SCAM_TYPES:
            raise ValueError("LLM returned an unsupported fraud_type.")
        if not analysis.findings:
            if analysis.fraud_type != "Unknown" or analysis.explanation != "Insufficient evidence.":
                raise ValueError("An unsupported conclusion must explicitly report insufficient evidence.")
            return
        by_id = {item.id: item.content for item in evidence}
        for finding in analysis.findings:
            content = by_id.get(finding.evidence_id)
            if content is None or finding.quote not in content:
                raise ValueError("Every finding must quote its referenced supplied evidence exactly.")

    @staticmethod
    def _to_output(analysis: ScamAnalysis) -> ScamAgentOutput:
        reasons = [finding.observation for finding in analysis.findings]
        return ScamAgentOutput(
            status="SUCCESS", risk=round(analysis.confidence * 100), fraud_type=analysis.fraud_type,
            confidence=analysis.confidence, reason=reasons, evidence=analysis.findings,
            data={"explanation": analysis.explanation},
        )

    @staticmethod
    def _insufficient_result() -> ScamAgentOutput:
        return ScamAgentOutput(
            status="INSUFFICIENT_EVIDENCE", risk=0, fraud_type="Unknown", confidence=0.0,
            reason=["Insufficient evidence."], data={"explanation": "Insufficient evidence."},
        )
