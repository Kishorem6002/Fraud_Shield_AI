from faster_whisper import WhisperModel


class SpeechToTextService:
    def __init__(self):
        self.model = WhisperModel(
            "base",
            device="cpu",
            compute_type="int8"
        )

    def transcribe(self, audio_path: str) -> str:
        segments, info = self.model.transcribe(
            audio_path,
            beam_size=5
        )

        transcript = ""

        for segment in segments:
            transcript += segment.text + " "

        return transcript.strip()